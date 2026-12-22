from src.metric_runner import run_metric
from src.financial_metrics import (
    percentage_change,
    profit_margin,
    debt_to_assets,
    current_ratio
)

previous = {
    "revenue": 500,
    "net_profit": 80,
    "total_debt": 100,
    "total_assets": 350,
    "current_assets": 160,
    "current_liabilities": 100,
    "operating_cash_flow": 70
}

current = {
    "revenue": 600,
    "net_profit": "Unknown",
    "total_debt": 250,
    "total_assets": 400,
    "current_assets": 120,
    "current_liabilities": None,
    "operating_cash_flow": 30
}

#provides structured output - dict

report = {
    "Revenue Growth (%)": run_metric(
        percentage_change,
        previous.get("revenue"),
        current.get("revenue")
    ),

    "Net Profit Margin (%)": run_metric(
        profit_margin,
        current.get("net_profit"),
        current.get("revenue")
    ),

    "Debt-to-Assets Ratio (%)": run_metric(
        debt_to_assets,
        current.get("total_debt"),
        current.get("total_assets")
    ),

    "Current Ratio (x)": run_metric(
        current_ratio,
        current.get("current_assets"),
        current.get("current_liabilities")
    ),

    "Operating Cash Flow Growth (%)": run_metric(
        percentage_change,
        previous.get("operating_cash_flow"),
        current.get("operating_cash_flow")
    )
}

print("\nFINANCIAL RISK INTELLIGENCE PLATFORM")
print("------------------------------------")

for metric, result in report.items():

    if result["status"] == "analyzed":
        print(f"{metric}: {result['value']}")

    else:
        print(f"{metric}: {result['status']}")
        print(f"Reason: {result['reason']}")





print("\nFINANCIAL RISK INTELLIGENCE PLATFORM")
print("------------------------------------")

for metric, value in report.items():

    if value is None:
        print(f"{metric}: Insufficient data")
    else:
        print(f"{metric}: {value}")