"""Append-only application records. Each process connects to SQLite or PostgreSQL."""

import os, json, sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4
from . import config as cfg


def backend():
    return "PostgreSQL" if os.environ.get("RISK_DATABASE_URL") else "SQLite"


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


@contextmanager
def connection():
    url = os.environ.get("RISK_DATABASE_URL")
    if url:
        import psycopg

        c = psycopg.connect(url, connect_timeout=5)
    else:
        cfg.STATE.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(cfg.STATE / "analyst.sqlite3", timeout=10)
    try:
        yield lambda query, args=(): c.execute(
            query.replace("?", "%s") if url else query, args
        )
        c.commit()
    finally:
        c.close()


def init():
    with connection() as execute:
        execute("""CREATE TABLE IF NOT EXISTS risk_events_v1
          (event_id TEXT PRIMARY KEY, kind TEXT NOT NULL, reference TEXT NOT NULL,
           created TEXT NOT NULL, body TEXT NOT NULL)""")
        execute(
            "CREATE INDEX IF NOT EXISTS risk_lookup_v1 ON risk_events_v1(kind,reference,created)"
        )


def put(kind, ref, body):
    item = dict(id=uuid4().hex, saved=now(), **body)
    text = json.dumps(item, ensure_ascii=False, allow_nan=False)
    with connection() as execute:
        execute(
            "INSERT INTO risk_events_v1 VALUES (?,?,?,?,?)",
            (item["id"], kind, ref, item["saved"], text),
        )
    return item


def recent(kind, ref=None, limit=20):
    where, args = (
        ("kind=?", [kind]) if ref is None else ("kind=? AND reference=?", [kind, ref])
    )
    with connection() as execute:
        records = execute(
            "SELECT body FROM risk_events_v1 WHERE "
            + where
            + " ORDER BY created DESC LIMIT ?",
            (*args, limit),
        ).fetchall()
    return [json.loads(r[0]) for r in records]


def ping():
    with connection() as execute:
        execute("SELECT event_id FROM risk_events_v1 LIMIT 1")
