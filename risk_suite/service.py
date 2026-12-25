"""M9 and M12. Local API, durable reviews, operations and bounded connections to M7."""

import os, time, json, logging, threading, statistics, math
from collections import deque
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal
from . import config as cfg, bridge, evaluation, store
from .legacy import app as saved
from .legacy.app import Decision

saved.OUT = cfg.OUT
tools_enabled = os.getenv("RISK_TOOLS") == "1"
gemini_enabled = tools_enabled and os.getenv("RISK_ALLOW_GEMINI") == "1"
lock = threading.Lock()
monitor = threading.Lock()
durations = deque(maxlen=500)
totals = {"requests": 0, "errors_5xx": 0, "errors_4xx": 0, "tool_failures": 0}
logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app):
    store.init()
    yield


app = FastAPI(
    title="Financial Risk Intelligence Platform", version="1.1", lifespan=lifespan
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver", "api"]
)


@app.middleware("http")
async def track(req: Request, call_next):
    start = time.perf_counter()
    try:
        if req.method == "POST" and (
            req.headers.get("x-review") != "local"
            or req.headers.get("sec-fetch-site", "same-origin")
            not in ("same-origin", "none")
        ):
            from fastapi.responses import JSONResponse

            response = JSONResponse(
                {"detail": "Use the local dashboard."}, status_code=403
            )
        else:
            response = await call_next(req)
    except Exception as exc:
        from fastapi.responses import JSONResponse

        logger.error("Request failed (%s)", type(exc).__name__)
        response = JSONResponse(
            {"detail": "Internal error. Check database readiness and report format."},
            status_code=500,
        )
    ms = round((time.perf_counter() - start) * 1000, 3)
    with monitor:
        durations.append(ms)
        totals["requests"] += 1
        if response.status_code >= 500:
            totals["errors_5xx"] += 1
        elif response.status_code >= 400:
            totals["errors_4xx"] += 1
    route = getattr(req.scope.get("route"), "path", "unknown")
    logger.info(json.dumps(dict(route=route, status=response.status_code, ms=ms)))
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
            if route != "/docs"
            else "frame-ancestors 'none'",
        }
    )
    return response


@app.get("/", response_class=HTMLResponse)
def home():
    page = (cfg.BASE / "ui" / "dashboard.html").read_text(encoding="utf8")
    return page.replace("{{BACKEND}}", store.backend())


@app.get("/health")
def health():
    return {
        "status": "ok",
        "mode": "local",
        "tools": tools_enabled,
        "gemini_allowed": gemini_enabled,
    }


@app.get("/ready")
def ready():
    try:
        store.ping()
    except Exception:
        raise HTTPException(503, "Database unavailable.") from None
    return {"database": store.backend(), "ready": True}


@app.get("/api/operations")
def stats():
    with monitor:
        times = sorted(durations)
        return dict(
            **totals,
            samples=len(times),
            p95_ms=times[math.ceil(0.95 * len(times)) - 1] if times else 0,
            mean_ms=round(statistics.mean(times), 2) if times else 0,
            backend=store.backend(),
            tools=tools_enabled,
            gemini=gemini_enabled,
            availability=bridge.available(),
        )


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return "".join(
        f"financial_{k} {v}\n" for k, v in stats().items() if type(v) in (int, float)
    )


@app.get("/api/reports")
def reports():
    return saved.reports()


@app.get("/api/reports/{key}")
def report(key: str):
    start = time.perf_counter()
    data = saved.snapshot(key)
    data["history"] = store.recent("review", data["revision"])
    path = saved.inputs()[key][2]
    raw = saved.load(path)
    anomaly = raw.get("anomaly_detection", {})
    data["anomaly_status"] = (
        str(anomaly.get("status", "not_assessed"))
        if isinstance(anomaly, dict)
        else "not_assessed"
    )
    data["read_ms"] = round((time.perf_counter() - start) * 1000, 2)
    return data


@app.post("/api/reports/{key}/reviews")
def review(key: str, body: Decision):
    data = saved.snapshot(key)
    if body.revision != data["revision"]:
        raise HTTPException(409, "Report changed. Refresh before reviewing.")
    if data["evidence"]["status"] != "review" or not body.note.strip():
        raise HTTPException(422, "Only matched claims with a note can be reviewed.")
    store.put(
        "review",
        body.revision,
        {"decision": body.decision, "note": body.note.strip(), "key": key},
    )
    return store.recent("review", body.revision)


@app.get("/api/evaluation")
def evaluate():
    return evaluation.evaluate()


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    market: Literal["india", "us"]
    task: str = Field(max_length=32)
    question: str = Field(default="", max_length=600)
    online: bool = False


@app.post("/api/tools")
def invoke(body: Action):
    if not tools_enabled:
        raise HTTPException(403, "Project tools are disabled on this server.")
    if body.online and not gemini_enabled:
        raise HTTPException(403, "Start with --gemini to allow external calls.")
    if not lock.acquire(blocking=False):
        raise HTTPException(409, "Another tool is running.")
    try:
        result = bridge.call(
            body.market, body.task, body.question, body.online and gemini_enabled
        )
        if result.get("status") in (
            "failed",
            "generation_unavailable",
            "source_or_index_missing",
            "blocked",
        ):
            with monitor:
                totals["tool_failures"] += 1
        return store.put(
            "job",
            body.market,
            dict(action=body.task, market=body.market, result=result),
        )
    except ValueError as exc:
        with monitor:
            totals["tool_failures"] += 1
        raise HTTPException(422, str(exc)) from None
    finally:
        lock.release()


@app.get("/api/jobs/{market}")
def jobs(market: Literal["india", "us"]):
    return store.recent("job", market, 5)


class JobReview(BaseModel):
    decision: Literal["supported", "needs_work", "uncertain"]
    note: str = Field(min_length=1, max_length=1500)


@app.post("/api/jobs/{market}/{run_id}/reviews")
def review_job(market: Literal["india", "us"], run_id: str, body: JobReview):
    job = next((x for x in store.recent("job", market, 5) if x["id"] == run_id), None)
    if not job:
        raise HTTPException(404, "Choose a recent run.")
    if job["result"].get("status") != "needs_human_review" or not body.note.strip():
        raise HTTPException(422, "This job has no reviewable result.")
    return store.put(
        "job_review", run_id, dict(decision=body.decision, note=body.note.strip())
    )


@app.get("/api/jobs/{market}/{run_id}/reviews")
def history(market: Literal["india", "us"], run_id: str):
    if not any(j["id"] == run_id for j in store.recent("job", market, 5)):
        raise HTTPException(404)
    return store.recent("job_review", run_id)
