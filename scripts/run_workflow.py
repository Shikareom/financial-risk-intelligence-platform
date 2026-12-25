"""Run from your project root with python -m scripts.run_workflow --market india."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from src.financial_workflow import build_workflow, COMPANIES


def main():
    parser = argparse.ArgumentParser(description="Run an FY2024 financial review.")
    parser.add_argument("--market", choices=sorted(COMPANIES), required=True)
    parser.add_argument("--saved-rag", action="store_true", help="Offline replay of outputs/<market>_rag.json")
    parser.add_argument("--question", default="")
    parser.add_argument("--llm", action="store_true", help="Send the question and selected excerpts to Gemini.")
    parser.add_argument("--review-queue", help="Optional section 9 review_queue.json")
    args = parser.parse_args()
    question = args.question.strip()
    if args.saved_rag and (question or args.llm):
        parser.error("--saved-rag uses the original question and runs without --llm.")
    if (args.llm or args.review_queue) and not (question or args.saved_rag):
        parser.error("--llm and --review-queue require a nonempty --question.")
    try:
        state = build_workflow().invoke(
            {"market": args.market, "saved_rag": args.saved_rag, "question": question,
             "use_llm": args.llm, "review_queue": args.review_queue or ""},
            config={"recursion_limit": 10},
        )
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))
    state.pop("review_queue", None)  # avoid publishing a private local path
    now = datetime.now(timezone.utc)
    state["created_utc"] = now.isoformat()
    directory = Path("outputs/workflows")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{args.market}_{now:%Y%m%dT%H%M%S_%fZ}.json"
    payload = json.dumps(state, ensure_ascii=False, indent=2, allow_nan=False)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(payload)
    print("Company:", state["report"]["company"])
    if args.saved_rag:
        print("Saved question:", state["question"])
    print("Route:", " -> ".join(state["trace"]))
    print("Review flags:", state["flags"])
    print("Missing or invalid checks:", state["missing"])
    print("Evidence passages:", len(state.get("evidence", [])))
    print("Matched Colab suggestions:", len(state.get("suggestions", [])))
    print("Status:", state["status"])
    print("Saved:", path)
    if state["status"] in {"failed","skipped","source_or_index_missing"}:
        print("Reason:", state.get("answer", {}).get("reason", "Inspect the saved report."))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
