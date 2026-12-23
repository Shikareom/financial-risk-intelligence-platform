import pytest

from src.llm_client import validate_explanation


def test_valid_explanation():

    result = {
        "summary": "Further investigation is required.",
        "investigation_questions": [
            "What caused the decline?"
        ]
    }

    assert validate_explanation(result) == result


def test_missing_summary():

    with pytest.raises(ValueError):

        validate_explanation({
            "investigation_questions": ["Why?"]
        })


def test_invalid_questions():

    with pytest.raises(ValueError):

        validate_explanation({
            "summary": "Example",
            "investigation_questions": "Invalid format"
        })