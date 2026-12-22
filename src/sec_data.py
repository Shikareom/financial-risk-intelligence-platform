import json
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

    term_debt = financials["term_debt"]
    short_term = financials["short_term_borrowings"]

    if term_debt is not None and short_term is not None:
        financials["total_debt"] = term_debt + short_term
    else:
        financials["total_debt"] = None

    return financials