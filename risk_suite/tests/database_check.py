"""Explicit integration check. Set RISK_DATABASE_URL to an empty test database."""

import os
from uuid import uuid4
from fastapi.testclient import TestClient
from risk_suite.service import app


def main():
    if not os.getenv("RISK_DATABASE_URL"):
        raise SystemExit("Provide a test PostgreSQL database.")
    note = "Integration check " + uuid4().hex
    path = "/api/reports/revenue"
    with TestClient(app) as c:
        assert c.get("/ready").json() == {"ready": True, "database": "PostgreSQL"}
        d = c.get(path).json()
        r = c.post(
            path + "/reviews",
            json=dict(decision="uncertain", note=note, revision=d["revision"]),
            headers={"x-review": "local"},
        )
        assert r.status_code == 200
    with TestClient(app) as c:
        assert c.get(path).json()["history"][0]["note"] == note
        assert c.get("/api/reports/future").json()["history"] == []
    print("PostgreSQL ready, saved, reopened, isolated by revision.")


if __name__ == "__main__":
    main()
