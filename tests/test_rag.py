import pytest

from src.document_processor import split_text
from src.retriever import (
    bm25_rank,
    dense_rank,
    fuse_rankings
)
from src.rag_engine import validate_rag_answer


def test_chunk_overlap():

    chunks = split_text(
        "one two three four five six",
        size=4,
        overlap=2
    )

    assert chunks == [
        "one two three four",
        "three four five six"
    ]


def test_bm25_rank():

    texts = [
        "Revenue from software",
        "Liquidity and cash management"
    ]

    assert bm25_rank("liquidity", texts)[0] == 1


def test_dense_rank():

    vectors = [[1, 0], [0, 1]]

    assert dense_rank([1, 0], vectors)[0] == 0


def test_rank_fusion():

    result = fuse_rankings(
        [1, 2, 3],
        [1, 3, 4]
    )

    assert result[0] == 1


def test_valid_citation():

    evidence = [{
        "id": "india-0001",
        "text": "Revenue from software services increased."
    }]

    answer = {
        "status": "answered",
        "claims": [{
            "text": "Software services revenue increased.",
            "chunk_id": "india-0001",
            "quote": "Revenue from software services increased."
        }]
    }

    assert validate_rag_answer(answer, evidence) == answer


def test_invented_citation():

    answer = {
        "status": "answered",
        "claims": [{
            "text": "A financial concern exists.",
            "chunk_id": "invented-id",
            "quote": "A financial concern exists."
        }]
    }

    with pytest.raises(ValueError):
        validate_rag_answer(answer, [])


def test_insufficient_evidence():

    answer = {
        "status": "insufficient_evidence",
        "claims": []
    }

    assert validate_rag_answer(answer, []) == answer