from src.financial_metrics import (
    percentage_change,
    profit_margin,
    debt_to_assets,
    current_ratio
)

from src.metric_runner import run_metric


def analyze_financials(previous, current):

    return {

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