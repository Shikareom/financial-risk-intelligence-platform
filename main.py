import argparse
import json
from pathlib import Path
from src.risk_engine import detect_risks
from src.llm_client import generate_explanation

from src.sec_data import (
    load_company_facts,
    extract_financials,
    ACCESSION
)

from src.indian_data import extract_indian_financials
from src.analysis import analyze_financials


# def build_report(market):
def build_report(market, use_llm=False):

    if market == "us":

        data = load_company_facts(
            "data/raw/apple/companyfacts.json"
        )

        company = data["entityName"]
        currency = "USD"
        source = "SEC EDGAR"
        reference = ACCESSION
        filename = "apple_analysis.json"

        previous = extract_financials(data, 2023)
        current = extract_financials(data, 2024)

    elif market == "india":

        company = "Infosys Limited"
        currency = "INR"
        source = "Infosys Consolidated Financial Statements"
        reference = "FY2024 Ind AS"
        filename = "infosys_analysis.json"

        previous, current = extract_indian_financials(
            "data/raw/infosys/financials_2024.pdf"
        )

    else:
        raise ValueError("Unsupported market.")

    metrics = analyze_financials(previous, current)

    report = {
        "company": company,
        "market": market,
        "currency": currency,
        "unit": "base currency units",
        "source": source,
        "source_reference": reference,
        "financials": {
            "2023": previous,
            "2024": current
        },
        "metrics": metrics
    }
#new addition

    findings = detect_risks(metrics, previous)

    report["risk_findings"] = findings

    report["anomaly_detection"] = {
        "status": "not_assessed",
        "reason": "Validated real-world reference model not available."
    }

    if use_llm:
        report["ai_explanation"] = generate_explanation(findings)
    else:
        report["ai_explanation"] = {
            "status": "skipped",
            "reason": "LLM analysis not requested."
        }

    Path("outputs").mkdir(exist_ok=True)

    output_path = Path("outputs") / filename

    with output_path.open("w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("FINANCIAL RISK INTELLIGENCE PLATFORM")
    print("------------------------------------")
    print("Company:", company)
    print("Market:", market)
    print("Currency:", currency)

    for name, result in metrics.items():
        print(f"{name}: {result}")

    print("\nReport saved:", output_path)

    return report


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--market",
        choices=["us", "india"],
        default="us"
    )


    parser.add_argument(
        "--llm",
        action="store_true"
    )
    args = parser.parse_args()

    build_report(args.market, args.llm)
    