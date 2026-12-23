from math import isfinite

from src.financial_metrics import profit_margin
from src.metric_runner import run_metric


def detect_risks(metrics, previous):

    previous_margin = run_metric(
        profit_margin,
        previous.get("net_profit"),
        previous.get("revenue")
    )

    rules = {
        "Revenue Growth (%)": (
            lambda value: value < 0,
            "Negative revenue growth"
        ),

        "Net Profit Margin (%)": (
            lambda value: (
                value <= 0
                or (
                    previous_margin["status"] == "analyzed"
                    and value < previous_margin["value"]
                )
            ),
            "Non-positive or declining profit margin"
        ),

        "Debt-to-Assets Ratio (%)": (
            lambda value: value >= 50,
            "Debt-to-assets ratio at or above 50%"
        ),

        "Current Ratio (x)": (
            lambda value: value < 1,
            "Current ratio below 1"
        ),

        "Operating Cash Flow Growth (%)": (
            lambda value: value < 0,
            "Declining operating cash flow"
        )
    }

    findings = {}

    for name, (condition, description) in rules.items():

        metric = metrics.get(name, {})
        value = metric.get("value")

        if (
            metric.get("status") != "analyzed"
            or type(value) not in (int, float)
            or not isfinite(value)
        ):
            findings[name] = {
                "status": "unavailable",
                "value": None,
                "reason": "Valid metric not available."
            }
            continue

        flagged = condition(value)

        findings[name] = {
            "status": "review" if flagged else "not_flagged",
            "value": value,
            "rule": description
        }

    return findings