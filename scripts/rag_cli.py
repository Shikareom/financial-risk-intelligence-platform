import argparse
import json
from pathlib import Path

from src.retriever import build_index
from src.rag_engine import ask_question


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--market",
        choices=["us", "india"],
        required=True
    )

    parser.add_argument("--build", action="store_true")
    parser.add_argument("--question")
    parser.add_argument("--llm", action="store_true")

    args = parser.parse_args()

    if not args.build and not args.question:
        parser.error("Provide --build or --question.")

    if args.build:

        count = build_index(args.market)

        print(f"Indexed {count} document chunks.")

    if args.question:

        report = ask_question(
            args.market,
            args.question,
            args.llm
        )

        print(json.dumps(
            report,
            indent=2,
            ensure_ascii=False
        ))

        Path("outputs").mkdir(exist_ok=True)

        output = Path("outputs") / f"{args.market}_rag.json"

        output.write_text(
            json.dumps(
                report,
                indent=2,
                ensure_ascii=False,
                allow_nan=False
            ),
            encoding="utf-8"
        )

        print("Saved:", output)


if __name__ == "__main__":
    main()