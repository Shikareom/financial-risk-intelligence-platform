"""Regression checks for Apple's 2024 10-K, including its FY2023 comparative."""
import pytest

from src.sec_data import ACCESSION, extract_financials


def balance(value, **overrides):
    record = {
        "form": "10-K", "accn": ACCESSION, "end": "2024-09-28", "val": value
    }
    return {**record, **overrides}


def extract(year=2024, **tags):
    facts = {name: {"units": {"USD": rows}} for name, rows in tags.items()}
    return extract_financials({"facts": {"us-gaap": facts}}, year)


def test_fy2024_commercial_paper_and_term_debt_are_each_counted_once():
    # These inputs reproduce the six results from the local Company Facts check.
    result = extract(
        Assets=[balance(364_980_000_000)],
        CommercialPaper=[balance(9_967_000_000)],
        LongTermDebt=[balance(96_662_000_000)],
        LongTermDebtCurrent=[balance(10_912_000_000)],
        LongTermDebtNoncurrent=[balance(85_750_000_000)],
    )
    assert result["short_term_borrowings"] == 9_967_000_000
    assert result["term_debt"] == 96_662_000_000
    assert result["total_debt"] == 106_629_000_000
    assert round(result["total_debt"] / result["total_assets"] * 100, 2) == 29.22


@pytest.mark.parametrize("amount", [0, 30])
def test_explicit_borrowings_take_priority_including_zero(amount):
    result = extract(ShortTermBorrowings=[balance(amount)],
                     CommercialPaper=[balance(10)], LongTermDebt=[balance(100)])
    assert result["short_term_borrowings"] == amount
    assert result["total_debt"] == 100 + amount


def test_no_short_term_amount_remains_unknown():
    assert extract(LongTermDebt=[balance(100)])["total_debt"] is None


def test_no_term_debt_remains_unknown():
    assert extract(CommercialPaper=[balance(10)])["total_debt"] is None


@pytest.mark.parametrize("rows", [
    [balance(20), balance(25)], [balance("bad")], [balance(None)],
])
def test_bad_or_conflicting_primary_records_do_not_activate_fallback(rows):
    result = extract(ShortTermBorrowings=rows, CommercialPaper=[balance(10)],
                     LongTermDebt=[balance(100)])
    assert result["short_term_borrowings"] is None
    assert result["total_debt"] is None


def test_other_period_primary_cannot_block_a_valid_fallback():
    result = extract(ShortTermBorrowings=[balance(30, end="2023-09-30")],
                     CommercialPaper=[balance(10)], LongTermDebt=[balance(100)])
    assert result["total_debt"] == 110


def test_only_matching_instant_and_filing_are_used():
    result = extract(CommercialPaper=[
        balance(12, accn="different-filing"), balance(13, form="10-Q"),
        balance(14, start="2023-10-01"), balance(15, end="2023-09-30"),
        balance(10), balance(10),
    ], LongTermDebt=[balance(100)])
    assert result["total_debt"] == 110


def test_comparative_period_uses_its_own_balance():
    result = extract(2023, CommercialPaper=[
        balance(9_967_000_000), balance(5_985_000_000, end="2023-09-30")
    ], LongTermDebt=[balance(105_103_000_000, end="2023-09-30")])
    assert result["total_debt"] == 111_088_000_000


@pytest.mark.parametrize("rows", [
    [balance(10), balance(11)], [balance(True)], [balance("10")],
    [balance(float("inf"))], [balance(float("nan"))], [balance(-1)],
])
def test_unusable_commercial_paper_does_not_create_a_total(rows):
    result = extract(CommercialPaper=rows, LongTermDebt=[balance(100)])
    assert result["short_term_borrowings"] is None
    assert result["total_debt"] is None


def test_non_usd_commercial_paper_is_not_used():
    facts = {
        "LongTermDebt": {"units": {"USD": [balance(100)]}},
        "CommercialPaper": {"units": {"EUR": [balance(10)]}},
    }
    result = extract_financials({"facts": {"us-gaap": facts}}, 2024)
    assert result["total_debt"] is None
