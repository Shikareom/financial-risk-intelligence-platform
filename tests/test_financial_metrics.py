import pytest

from src.financial_metrics import (
    percentage_change,
    profit_margin,
    debt_to_assets,
    current_ratio
)

@pytest.mark.parametrize(
    "previous, current, expected",
    [
        (500, 600, 20.0),
        (500, 400, -20.0),
        (500, 500, 0.0),
        (None, 600, None),
        (500, None, None),
        (0, 500, None),
        (-100, 50, None)
    ]
)
def test_percentage_change(previous, current, expected):

    result = percentage_change(previous, current)

    assert result == expected



@pytest.mark.parametrize(
    "function, numerator, denominator, expected",
    [
        (profit_margin, 50, 600, 8.33),
        (profit_margin, -50, 600, -8.33),
        (debt_to_assets, 250, 400, 62.5),
        (current_ratio, 120, 150, 0.8),
        (profit_margin, 0, 600, 0.0),
        (current_ratio, 120, 0, None)
    ]
)

def test_financial_ratios(
    function, numerator, denominator, expected
):

    result = function(numerator, denominator)

    assert result == expected

@pytest.mark.parametrize(
    "invalid_value",
    [
        "600",
        "Unknown",
        True,
        float("nan"),
        float("inf")
    ]
)
def test_invalid_number(invalid_value):

    with pytest.raises(ValueError):

        profit_margin(invalid_value, 600)