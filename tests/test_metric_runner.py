from src.metric_runner import run_metric

from src.financial_metrics import (
    profit_margin,
    current_ratio
)


def test_successful_execution():

    result = run_metric(profit_margin, 50, 600)

    assert result["status"] == "analyzed"
    assert result["value"] == 8.33
    assert result["reason"] is None


def test_invalid_input():

    result = run_metric(profit_margin, "Unknown", 600)

    assert result["status"] == "invalid_input"
    assert result["value"] is None
    assert result["reason"] is not None


def test_missing_data():

    result = run_metric(current_ratio, 120, None)

    assert result["status"] == "unavailable"
    assert result["value"] is None
    assert result["reason"] is not None