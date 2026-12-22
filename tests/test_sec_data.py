from src.sec_data import extract_fact, ACCESSION


def make_record(value, accession=ACCESSION):
    return {
        "val": value,
        "form": "10-K",
        "accn": accession,
        "end": "2024-09-28"
    }


def make_facts(records):
    return {
        "Assets": {
            "units": {
                "USD": records
            }
        }
    }


def test_extract_valid_fact():

    facts = make_facts([make_record(1000)])

    assert extract_fact(
        facts, "Assets", "2024-09-28"
    ) == 1000


def test_missing_fact():

    assert extract_fact(
        {}, "Assets", "2024-09-28"
    ) is None


def test_conflicting_facts():

    facts = make_facts([
        make_record(1000),
        make_record(2000)
    ])

    assert extract_fact(
        facts, "Assets", "2024-09-28"
    ) is None


def test_ignore_different_filing():

    facts = make_facts([
        make_record(1000),
        make_record(2000, "different-filing")
    ])

    assert extract_fact(
        facts, "Assets", "2024-09-28"
    ) == 1000