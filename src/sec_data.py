import json
import math
from pathlib import Path

ACCESSION = "0000320193-24-000123"

PERIODS = {
    2023: ("2022-09-25", "2023-09-30"),
    2024: ("2023-10-01", "2024-09-28")
}

FLOW_TAGS = {
    "revenue": "RevenueFromContractWithCustomerExcludingAssessedTax",
    "net_profit": "NetIncomeLoss",
    "operating_cash_flow": "NetCashProvidedByUsedInOperatingActivities"
}

BALANCE_TAGS = {
    "total_assets": "Assets",
    "current_assets": "AssetsCurrent",
    "current_liabilities": "LiabilitiesCurrent",
    "term_debt": "LongTermDebt",
    "short_term_borrowings": "ShortTermBorrowings"
}


def load_company_facts(file_path):
    with Path(file_path).open(encoding="utf-8") as file:
        return json.load(file)


def extract_fact(facts, tag, end, start=None):

    records = (
        facts.get(tag, {})
        .get("units", {})
        .get("USD", [])
    )

    values = {
        record["val"]
        for record in records
        if record.get("form") == "10-K"
        and record.get("accn") == ACCESSION
        and record.get("end") == end
        and record.get("start") == start
        and type(record.get("val")) in (int, float)
    }

    if len(values) != 1:
        return None

    return values.pop()


def _apple_short_term_fallback(facts, end):
    """Use Apple's commercial paper only when the primary balance is absent."""
    # extract_fact also returns None for conflicting or malformed facts.
    # Keep those cases unresolved instead of hiding them with another tag.
    primary_tag = BALANCE_TAGS["short_term_borrowings"]
    records = facts.get(primary_tag, {}).get("units", {}).get("USD", [])
    if any(
        row.get("form") == "10-K"
        and row.get("accn") == ACCESSION
        and row.get("end") == end
        and row.get("start") is None
        for row in records
    ):
        return None

    # This module is scoped to Apple's 2024 10-K and its comparative period.
    paper = extract_fact(facts, "CommercialPaper", end)
    if paper is None or paper < 0 or not math.isfinite(paper):
        return None
    return paper


def extract_financials(company_facts, year):

    facts = company_facts["facts"]["us-gaap"]
    start, end = PERIODS[year]

    financials = {}

    for field, tag in FLOW_TAGS.items():
        financials[field] = extract_fact(
            facts, tag, end, start
        )

    for field, tag in BALANCE_TAGS.items():
        financials[field] = extract_fact(
            facts, tag, end
        )

    if financials["short_term_borrowings"] is None:
        financials["short_term_borrowings"] = _apple_short_term_fallback(
            facts, end
        )

    term_debt = financials["term_debt"]
    short_term = financials["short_term_borrowings"]

    if term_debt is not None and short_term is not None:
        financials["total_debt"] = term_debt + short_term
    else:
        financials["total_debt"] = None

    return financials