"""Run python -m scripts.review_agent --help from the project root."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from src.disclosure_tool import check_export, checked_classifier
from src.review_agent import COMPANIES, TASKS, build_agent


def main():
    p = argparse.ArgumentParser(
        description="FY2024 analyst tools and optional local LoRA inference"
    )
    p.add_argument("--market", choices=list(COMPANIES))
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--task", choices=TASKS[:-1], help="Choose an offline tool.")
    group.add_argument(
        "--ask-gemini", help="Send this request to Gemini for one tool selection."
    )
    group.add_argument(
        "--check-export",
        action="store_true",
        help="Validate M6B metadata without torch.",
    )
    group.add_argument(
        "--check-cpu", action="store_true", help="Compare CPU labels with Colab."
    )
    p.add_argument(
        "--model-dir", type=Path, default=Path("models/disclosure_v1_verified")
    )
    p.add_argument(
        "--local",
        action="store_true",
        help="Apply LoRA if a disclosure review is available.",
    )
    p.add_argument(
        "--allow-download",
        action="store_true",
        help="Allow Hugging Face to fetch the original base weights.",
    )
    a = p.parse_args()
    if a.allow_download and not (a.local or a.check_cpu):
        p.error("Use --allow-download only with --check-cpu or --local.")
    if a.local and a.task != "disclosures":
        p.error("Local inference needs an explicit --task disclosures.")
    try:
        if a.check_export:
            exp = check_export(a.model_dir)
            print(
                "M6B metadata and dataset checks passed.",
                exp["model_id"],
                exp["revision"],
            )
            return 0
        if a.check_cpu:
            _, details = checked_classifier(a.model_dir, a.allow_download)
            print("CPU replay matched 25/25 Colab predictions.", details["revision"])
            return 0
        if not a.market:
            p.error("Choose --market india or --market us.")
        agent = build_agent(a.model_dir if a.local else None, a.allow_download)
        state = agent.invoke(
            {"market": a.market, "task": a.task or "", "request": a.ask_gemini or ""},
            config={"recursion_limit": 10},
        )
        result = state["result"]
        now = datetime.now(UTC)
        result["created_utc"] = now.isoformat()
        out = Path("outputs/agent_reviews")
        out.mkdir(parents=True, exist_ok=True)
        path = out / f"{a.market}_{now:%Y%m%dT%H%M%S_%fZ}.json"
        payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
        with path.open("x", encoding="utf-8") as file:
            file.write(payload)
        print("Issuer:", result["company"], "FY2024")
        print("Tool:", result["task"], "| Route:", " -> ".join(result["trace"]))
        print("Status:", result["status"])
        for key in (
            "metric",
            "value",
            "flags",
            "incomplete",
            "saved_question",
            "reason",
        ):
            if key in result:
                print(key, ascii(result[key]))
        for row in result.get("reviews", []):
            print(
                ascii(row["id"]),
                ascii(row["location"]),
                row.get("suggestion") or "manual",
                row.get("model_status", ""),
                row["status"],
            )
        print("Saved:", path)
        return 0
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
