from src.indian_data import parse_amount, extract_row


def test_parse_amount():
    assert parse_amount("153,670") == 153670


def test_negative_amount():
    assert parse_amount("(2,000)") == -2000


def test_extract_revenue():
    text = "Revenue from operations 2.18 153,670 146,767"

    assert extract_row(
        text, "Revenue from operations"
    ) == (153670, 146767)


def test_missing_row():

    assert extract_row(
        "", "Total assets"
    ) == (None, None)


def test_conflicting_rows():

    text = """
    Total assets 1000 900
    Total assets 2000 900
    """

    assert extract_row(
        text, "Total assets"
    ) == (None, None)