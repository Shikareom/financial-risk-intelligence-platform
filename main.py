import json
from pathlib import Path

from src.sec_data import (
    load_company_facts,
    extract_financials,
    ACCESSION
)

from src.financial_metrics import (
    percentage_change,
    profit_margin,
    debt_to_assets,
    current_ratio
)

from src.metric_runner import run_metric


# Load real company data

company = load_company_facts(
    "data/raw/apple/companyfacts.json"
)

previous = extract_financials(company, 2023)
current = extract_financials(company, 2024)


# Calculate financial metrics

metrics = {
    "Revenue Growth (%)": run_metric(
        percentage_change,
        previous["revenue"],
        current["revenue"]
    ),

    "Net Profit Margin (%)": run_metric(
        profit_margin,
        current["net_profit"],
        current["revenue"]
    ),

    "Debt-to-Assets Ratio (%)": run_metric(
        debt_to_assets,
        current["total_debt"],
        current["total_assets"]
    ),

    "Current Ratio (x)": run_metric(
        current_ratio,
        current["current_assets"],
        current["current_liabilities"]
    ),

    "Operating Cash Flow Growth (%)": run_metric(
        percentage_change,
        previous["operating_cash_flow"],
        current["operating_cash_flow"]
    )
}


# Display results

print("FINANCIAL RISK INTELLIGENCE PLATFORM")
print("------------------------------------")
print("Company:", company["entityName"])
print("Reporting year: 2024\n")

for name, result in metrics.items():
    print(f"{name}: {result}")


# Generate a structured report

report = {
    "company": company["entityName"],
    "source": "SEC EDGAR",
    "filing_accession": ACCESSION,
    "currency": "USD",
    "financials": {
        "2023": previous,
        "2024": current
    },
    "metrics": metrics
}

Path("outputs").mkdir(exist_ok=True)

with open(
    "outputs/apple_analysis.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(report, file, indent=4, allow_nan=False)

print("\nReport saved: outputs/apple_analysis.json")