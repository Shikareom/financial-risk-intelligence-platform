from fastapi.testclient import TestClient
import pytest, json
from risk_suite.legacy import app as api
from risk_suite.legacy.checks import screen, METRICS
from risk_suite.legacy.evaluate import cases
from risk_suite.legacy.checks import audit


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "OUT", tmp_path)
    return TestClient(api.app)


@pytest.mark.parametrize("name,case,expected", list(cases()))
def test_audit(name, case, expected):
    assert audit(case, "india")["status"] == expected


def report():
    return api.load(api.SAMPLE / "infosys.json")


def test_overview(client):
    assert client.get("/").status_code == 200
    d = client.get("/api/reports/revenue").json()
    assert d["summary"]["metrics"][3]["value"] == 2.31
    assert d["summary"]["metrics"][2]["value"] == 0
    assert d["evidence"]["hits"] == 1
    assert d["example"]


def test_offline_india(client):
    (api.OUT / "infosys_analysis.json").write_text(json.dumps(report()))
    assert (
        client.get("/api/reports/india").json()["evidence"]["status"] == "no_document"
    )


def test_us_and_malformed_evidence(client):
    r = report()
    r.update(company="Apple Inc.", market="us", source_reference="0000320193-24-000123")
    (api.OUT / "apple_analysis.json").write_text(json.dumps(r))
    (api.OUT / "us_rag.json").write_text("broken")
    d = client.get("/api/reports/us").json()
    assert (
        d["evidence"]["status"] == "blocked" and d["summary"]["company"] == "Apple Inc."
    )


def test_mismatch(client):
    (api.OUT / "apple_analysis.json").write_text(json.dumps(report()))
    assert client.get("/api/reports/us").status_code == 422


@pytest.mark.parametrize("v", [None, True, "0", float("inf")])
def test_unknown(v):
    r = report()
    r["metrics"][METRICS[2]]["value"] = v
    assert screen(r, "india")["metrics"][2]["status"] == "unknown"


def test_review(client):
    rev = client.get("/api/reports/revenue").json()["revision"]
    body = dict(
        revision=rev, decision="supported", note="Confirm the labels on page 38."
    )
    url = "/api/reports/revenue/reviews"
    assert client.post(url, json=body).status_code == 403
    h = {"x-review": "local"}
    assert client.post(url, json=body, headers=h).status_code == 200
    assert (
        client.get("/api/reports/revenue").json()["history"][0]["note"] == body["note"]
    )
    assert client.get("/api/reports/future").json()["history"] == []
    assert (
        client.post(url, json=dict(body, revision="x" * 64), headers=h).status_code
        == 409
    )
    rev = client.get("/api/reports/future").json()["revision"]
    assert (
        client.post(
            "/api/reports/future/reviews", json=dict(body, revision=rev), headers=h
        ).status_code
        == 422
    )
