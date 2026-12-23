import hashlib
import json
import re
import sqlite3

from functools import lru_cache
from pathlib import Path

import numpy as np

from src.document_processor import SOURCES, load_chunks


EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
RERANKER_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"

INDEX_DIR = Path("data/processed/rag")


@lru_cache(maxsize=1)
def get_embedder():

    from fastembed import TextEmbedding

    return TextEmbedding(
        model_name=EMBEDDING_MODEL,
        cache_dir="models/fastembed"
    )


@lru_cache(maxsize=1)
def get_reranker():

    from fastembed.rerank.cross_encoder import TextCrossEncoder

    return TextCrossEncoder(
        model_name=RERANKER_MODEL,
        cache_dir="models/fastembed"
    )


def source_hash(market):

    path = Path(SOURCES[market]["path"])

    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_index(market):

    chunks = load_chunks(market)

    texts = [chunk["text"] for chunk in chunks]

    vectors = list(
        get_embedder().passage_embed(texts, batch_size=16)
    )

    if len(vectors) != len(chunks):
        raise ValueError("Embedding count mismatch.")

    index = {
        "market": market,
        "year": 2024,
        "model": EMBEDDING_MODEL,
        "source_hash": source_hash(market),
        "chunks": chunks,
        "vectors": [vector.tolist() for vector in vectors]
    }

    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    path = INDEX_DIR / f"{market}.json"
    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(index, allow_nan=False),
        encoding="utf-8"
    )

    temporary.replace(path)

    return len(chunks)


def load_index(market):

    path = INDEX_DIR / f"{market}.json"

    if not path.exists():
        raise FileNotFoundError("Build the RAG index first.")

    index = json.loads(path.read_text(encoding="utf-8"))

    if (
        index["market"] != market
        or index["model"] != EMBEDDING_MODEL
        or index["source_hash"] != source_hash(market)
        or any(
            chunk["market"] != market
            for chunk in index["chunks"]
        )
    ):
        raise ValueError("Index mismatch. Rebuild the index.")

    return index


def dense_rank(query_vector, vectors, limit=12):

    matrix = np.asarray(vectors, dtype=float)
    query = np.asarray(query_vector, dtype=float)

    norms = np.linalg.norm(matrix, axis=1)
    query_norm = np.linalg.norm(query)

    if np.any(norms == 0) or query_norm == 0:
        raise ValueError("Invalid zero-length embedding.")

    scores = (matrix @ query) / (norms * query_norm)

    return np.argsort(-scores)[:limit].tolist()


def bm25_rank(query, texts, limit=12):

    words = re.findall(r"[a-zA-Z0-9]+", query.lower())

    stopwords = {
        "the", "a", "an", "is", "of", "to",
        "in", "and", "what", "how", "were", "was"
    }

    words = [
        word for word in dict.fromkeys(words)
        if word not in stopwords
    ]

    if not words:
        return []

    search_query = " OR ".join(
        f'"{word}"' for word in words
    )

    with sqlite3.connect(":memory:") as database:

        database.execute(
            "CREATE VIRTUAL TABLE chunks USING fts5(text)"
        )

        database.executemany(
            "INSERT INTO chunks(rowid, text) VALUES (?, ?)",
            [
                (i + 1, text)
                for i, text in enumerate(texts)
            ]
        )

        rows = database.execute(
            """
            SELECT rowid
            FROM chunks
            WHERE chunks MATCH ?
            ORDER BY bm25(chunks), rowid
            LIMIT ?
            """,
            (search_query, limit)
        ).fetchall()

    return [row[0] - 1 for row in rows]


def fuse_rankings(*rankings):

    scores = {}

    for ranking in rankings:

        for position, item in enumerate(ranking, start=1):

            scores[item] = (
                scores.get(item, 0)
                + 1 / (60 + position)
            )

    return sorted(
        scores,
        key=lambda item: (-scores[item], item)
    )


def retrieve(market, query, top_k=5):

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    index = load_index(market)

    chunks = index["chunks"]

    texts = [chunk["text"] for chunk in chunks]

    query_vector = next(
        iter(get_embedder().query_embed(query))
    )

    dense = dense_rank(query_vector, index["vectors"])

    sparse = bm25_rank(query, texts)

    combined = fuse_rankings(dense, sparse)[:12]

    candidates = [chunks[i] for i in combined]

    scores = list(
        get_reranker().rerank(
            query,
            [chunk["text"] for chunk in candidates]
        )
    )

    if len(scores) != len(candidates):
        raise ValueError("Reranking score count mismatch.")

    ranked = sorted(
        zip(candidates, scores),
        key=lambda pair: float(pair[1]),
        reverse=True
    )

    return [
        {
            **chunk,
            "rerank_score": float(score)
        }
        for chunk, score in ranked[:top_k]
    ]