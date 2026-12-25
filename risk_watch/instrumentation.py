"""Measure vetted tool calls without recording question text, answers or secrets."""
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path
from threading import Lock
import asyncio
import logging
import os
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "outputs" / "risk_watch" / "live.prom"
OUTCOMES = frozenset({
    "blocked", "failed", "skipped", "generation_unavailable",
    "source_or_index_missing", "unavailable", "metric_found", "retrieval_only",
    "metadata_checked", "replayed", "needs_human_review", "screen_only",
    "insufficient_evidence", "unsupported", "saved_evidence_only",
})
LOG = logging.getLogger("uvicorn.error")


class MeasuredTools:
    """Delegate to the original bridge and time each call, including worker startup."""
    def __init__(self, original):
        self.original = original
        self.allowed = frozenset(original.TASKS)
        self.lock = Lock()
        self.calls = Counter()
        self.total = Counter()
        self.last = {}

    def __getattr__(self, name):
        return getattr(self.original, name)

    def call(self, market, task, question="", online=False):
        name = task if task in self.allowed else "other"
        start = time.perf_counter()
        outcome = "exception"
        try:
            result = self.original.call(market, task, question, online)
            status = result.get("status") if isinstance(result, dict) else None
            outcome = status if isinstance(status, str) and status in OUTCOMES else "other"
            return result
        finally:
            elapsed = time.perf_counter() - start
            with self.lock:
                self.calls[name, outcome] += 1
                self.total[name] += elapsed
                self.last[name] = elapsed

    def render(self):
        rows = ['# TYPE risk_tool_calls_total counter']
        with self.lock:
            for (task, outcome), count in sorted(self.calls.items()):
                rows.append(f'risk_tool_calls_total{{task="{task}",outcome="{outcome}"}} {count}')
            rows.append('# TYPE risk_tool_seconds_total counter')
            for task, seconds in sorted(self.total.items()):
                rows.append(f'risk_tool_seconds_total{{task="{task}"}} {seconds:.6f}')
            rows.append('# TYPE risk_tool_last_seconds gauge')
            for task, seconds in sorted(self.last.items()):
                rows.append(f'risk_tool_last_seconds{{task="{task}"}} {seconds:.6f}')
        return '\n'.join(rows) + '\n'


def publish(service, tools, path=SNAPSHOT):
    """Atomic replacement prevents Docker reading an incomplete file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = f"risk_live_snapshot_unixtime {time.time():.3f}\n"
    data += service.metrics() + tools.render()
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", newline="\n",
                                         dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(data)
        if os.name == "posix":
            tmp.chmod(0o644)
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def instrument(service, path=SNAPSHOT):
    """Keep the original lifespan, routes, request checks and project environment."""
    app = service.app
    if isinstance(service.bridge, MeasuredTools):
        return app
    original = service.bridge
    measured = MeasuredTools(original)
    previous = app.router.lifespan_context

    async def sampler():
        while True:
            try:
                await asyncio.to_thread(publish, service, measured, path)
            except Exception as exc:
                LOG.warning("Metrics snapshot unavailable (%s)", type(exc).__name__)
            await asyncio.sleep(5)

    @asynccontextmanager
    async def lifespan(application):
        async with previous(application) as state:
            job = asyncio.create_task(sampler())
            try:
                yield state
            finally:
                job.cancel()
                try:
                    await job
                except asyncio.CancelledError:
                    pass

    service.bridge = measured
    app.router.lifespan_context = lifespan
    return app
