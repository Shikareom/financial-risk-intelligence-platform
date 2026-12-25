"""Exercise installed tools without changing any legacy outputs or model weights."""

from . import bridge, config as cfg
import time, json
from uuid import uuid4


def run(gemini=False, local=False):
    rows = []

    def check(market, task, q="", expect=(), value=None):
        start = time.perf_counter()
        try:
            r = bridge.call(market, task, q, online=gemini and task in bridge.ONLINE)
            status = r.get("status")
            ok = status in expect
            if value is not None:
                ok = ok and r.get("value") == value
            if task == "retrieve":
                ok = ok and bool(r.get("evidence"))
            if task == "planner":
                ok = ok and r.get("task") == "current_ratio"
            if task == "classify":
                ok = ok and any(x.get("suggestion") for x in r.get("reviews", []))
            if task == "disclosures":
                ok = ok and bool(r.get("reviews"))
        except ValueError as exc:
            ok, status = False, str(exc)
        rows.append(
            dict(
                market=market,
                task=task,
                passed=ok,
                status=status,
                ms=round(1000 * (time.perf_counter() - start), 1),
            )
        )
        print(market, task, "PASS" if ok else "CHECK", status)

    for market, q in [
        ("india", "What are the major revenue sources?"),
        ("us", "What risks are associated with manufacturing defects?"),
    ]:
        check(market, "screen", expect=("screen_only",))
        check(market, "disclosures", expect=("needs_human_review",))
        check(market, "retrieve", q, ("retrieval_only",))
        if gemini:
            check(market, "answer", q, ("needs_human_review",))
    check("india", "current_ratio", expect=("metric_found",), value=2.31)
    if gemini:
        check(
            "india", "planner", "Show the FY2024 current ratio", ("metric_found",), 2.31
        )
        check(
            "india",
            "answer",
            "What was Infosys actual annual revenue in FY2035?",
            ("insufficient_evidence",),
        )
    if local:
        check("india", "check_export", expect=("metadata_checked",))
        check("india", "check_cpu", expect=("replayed",))
        check("us", "classify", expect=("needs_human_review",))
    cfg.STATE.mkdir(exist_ok=True, parents=True)
    path = cfg.STATE / ("accept-" + uuid4().hex[:12] + ".json")
    with path.open("x", encoding="utf8") as f:
        json.dump(dict(gemini=gemini, local_classifier=local, checks=rows), f, indent=2)
    print("Saved", path)
    return int(any(not row["passed"] for row in rows))
