"""Entry point in the M7 interpreter. Call the real modules, with no CLI report overwrites."""

import contextlib, json, sys
from . import config as cfg
from .legacy.checks import audit


def run(p):
    task, market, question = p["task"], p["market"], p["question"]
    if task == "check_export":
        from src.disclosure_tool import check_export

        x = check_export(cfg.MODELS)
        return dict(
            status="metadata_checked", model=x["model_id"], revision=x["revision"]
        )
    if task == "check_cpu":
        from src.disclosure_tool import checked_classifier

        _, checks = checked_classifier(cfg.MODELS, False)
        return dict(status="replayed", verification=checks)
    if task in ("retrieve", "answer"):
        from src.financial_workflow import build_workflow

        state = build_workflow().invoke(
            dict(
                market=market,
                question=question,
                use_llm=task == "answer",
                saved_rag=False,
            ),
            config={"recursion_limit": 10},
        )
        reply = state.get("answer", {})
        ret = dict(
            status=state["status"],
            trace=state["trace"],
            evidence=state.get("evidence", []),
            market=market,
            question=question,
        )
        if task == "answer":
            if reply.get("status") == "generated_unverified":
                ret["answer"] = {
                    "status": "generated_unverified",
                    "result": reply["result"],
                }
                ret["audit"] = audit(ret, market)
                ret["status"] = {
                    "review": "needs_human_review",
                    "abstained": "insufficient_evidence",
                }.get(ret["audit"]["status"], "blocked")
            elif state["status"] not in (
                "source_or_index_missing",
                "insufficient_evidence",
            ):
                ret["status"] = "generation_unavailable"
        return ret
    from src.review_agent import build_agent

    agent = build_agent(
        folder=cfg.MODELS if task == "classify" else None, allow_download=False
    )
    name = {"classify": "disclosures", "planner": ""}.get(task, task)
    state = agent.invoke(
        {
            "market": market,
            "task": name,
            "request": question if task == "planner" else "",
        },
        config={"recursion_limit": 10},
    )
    return state["result"]


def main():
    try:
        args = json.load(sys.stdin)
        with contextlib.redirect_stdout(sys.stderr):
            result = run(args)
        print(json.dumps(result, allow_nan=False))
    except Exception as exc:
        if isinstance(exc, ImportError):
            hint = "Missing module or mismatched M7 interface. Check doctor and your existing CLI."
        elif isinstance(exc, FileNotFoundError):
            hint = "The required report, index or model file is missing."
        elif isinstance(exc, ValueError):
            hint = "Validation failed. Inspect the matching CLI output locally. Keep keys private."
        else:
            hint = "Tool execution failed. Check the project environment, caches and matching CLI."
        print(json.dumps({"problem": hint}))


if __name__ == "__main__":
    main()
