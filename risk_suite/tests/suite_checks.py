import json
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
from risk_suite import service as api, bridge, config as cfg, guard, evaluation as ev

H = {"X-Review": "local"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("RISK_DATABASE_URL", raising=False)
    monkeypatch.setattr(cfg, "STATE", tmp_path / "state")
    monkeypatch.setattr(cfg, "MODELS", tmp_path / "no-model")
    monkeypatch.setattr(api.saved, "OUT", tmp_path)
    monkeypatch.setattr(api, "tools_enabled", False)
    monkeypatch.setattr(api, "gemini_enabled", False)
    with TestClient(api.app) as c:
        yield c


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/docs",
        "/openapi.json",
        "/health",
        "/ready",
        "/metrics",
        "/api/reports",
        "/api/evaluation",
        "/api/operations",
        "/api/jobs/india",
        "/api/reports/future",
    ],
)
def test_read(client, path):
    response = client.get(path)
    assert (
        response.status_code == 200 and response.headers["cache-control"] == "no-store"
    )


def test_save(client):
    path = "/api/reports/revenue"
    d = client.get(path).json()
    assert d["summary"]["metrics"][3]["value"] == 2.31
    body = dict(
        decision="supported", note="Confirmed on page 38.", revision=d["revision"]
    )
    assert client.post(path + "/reviews", json=body).status_code == 403
    assert (
        client.post(
            path + "/reviews", json=body, headers={**H, "sec-fetch-site": "cross-site"}
        ).status_code
        == 403
    )
    assert client.post(path + "/reviews", json=body, headers=H).status_code == 200
    assert client.get(path).json()["history"][0]["note"] == body["note"]
    assert client.get("/api/reports/future").json()["history"] == []
    assert (
        client.post(
            path + "/reviews", json=dict(body, revision="0" * 64), headers=H
        ).status_code
        == 409
    )
    assert (
        client.post(path + "/reviews", json=dict(body, note=" "), headers=H).status_code
        == 422
    )


def test_abstention_is_not_approvable(client):
    path = "/api/reports/future"
    d = client.get(path).json()
    assert d["evidence"]["status"] == "abstained"
    assert (
        client.post(
            path + "/reviews",
            headers=H,
            json=dict(decision="supported", note="test", revision=d["revision"]),
        ).status_code
        == 422
    )


def test_job_scope(client, monkeypatch):
    path = "/api/tools"
    body = dict(market="india", task="disclosures")
    assert client.post(path, json=body, headers=H).status_code == 403
    monkeypatch.setattr(api, "tools_enabled", True)
    assert client.post(path, json=dict(body, online=True), headers=H).status_code == 403
    assert (
        client.post(path, json=dict(body, task="answer"), headers=H).status_code == 422
    )
    assert (
        client.post(path, json=dict(body, task="manual"), headers=H).status_code == 422
    )
    assert client.post(path, json=dict(body, other="no"), headers=H).status_code == 422
    monkeypatch.setattr(bridge, "call", lambda *a: dict(status="needs_human_review"))
    d = client.post(path, json=body, headers=H).json()
    url = "/api/jobs/india/" + d["id"] + "/reviews"
    assert client.get(url.replace("india", "us")).status_code == 404
    assert (
        client.post(
            url, json=dict(note="Check issuer.", decision="uncertain"), headers=H
        ).status_code
        == 200
    )
    assert client.get(url).json()[0]["decision"] == "uncertain"


@pytest.mark.parametrize(
    "market,task,q,net",
    [
        ("uk", "screen", "", False),
        ("us", "other", "", False),
        ("india", "planner", "test", False),
        ("india", "retrieve", "", False),
        ("india", "answer", "x" * 601, True),
    ],
)
def test_reject(market, task, q, net):
    with pytest.raises(ValueError):
        bridge.call(market, task, q, net)


def test_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(cfg, "PROJECT_PYTHON", tmp_path / "nonexistent")
    with pytest.raises(ValueError, match="interpreter"):
        bridge.call("india", "screen")


def sample():
    return json.loads(
        (cfg.BASE / "fixtures.jsonl").read_text(encoding="utf8").splitlines()[0]
    )


def test_eval():
    r = ev.evaluate()
    assert r["guard_passes"] == r["guard_count"] == 17
    assert r["rag"]["unsupported_claim_rate"] is None
    assert r["rag"]["correct_abstention_rate"] == 1


def test_false_claim():
    a = sample()
    a["report"]["answer"]["result"]["claims"][0]["text"] = (
        "All sales came from one client."
    )
    a["claim_supported"] = [False]
    d = ev.score([a])
    assert d["citation_match_rate"] == 1 and d["unsupported_claim_rate"] == 1


def test_rank():
    a = sample()
    a["relevant_ids"] = ["india-0177", "india-9999"]
    d = ev.score([a])
    assert d["recall_at_5"] == 0.5 and d["mrr_at_5"] == 0.5


def test_duplicates():
    with pytest.raises(ValueError):
        ev.score([sample(), sample()])


def test_classifier(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "MODELS", tmp_path)
    assert ev.classifier()["status"] == "no_export"
    labels = [
        "liquidity",
        "reporting",
        "concentration",
        "legal",
        "insufficient_evidence",
    ] * 5
    rows = [dict(id=i, expected=x, predicted=x) for i, x in enumerate(labels)]
    saved = {k: deepcopy(rows) for k in ("tfidf", "base", "tuned")}
    saved["base"][4]["predicted"] = "liquidity"
    f = tmp_path / "test_predictions.json"
    f.write_text(json.dumps(saved))
    result = ev.classifier()["models"]
    assert result["base"]["false_alerts"] == 1 and result["tuned"]["macro_f1"] == 1
    f.write_text("broken")
    assert ev.classifier()["status"] == "invalid_export"


def test_original_code_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "ROOT", tmp_path)
    monkeypatch.setattr(cfg, "STATE", tmp_path / "outputs")
    source = tmp_path / "main.py"
    source.write_text("before")
    (tmp_path / ".env").write_text("excluded")
    guard.check(True)
    guard.check(False)
    assert len(guard.scan()) == 1
    source.write_text("after")
    with pytest.raises(SystemExit):
        guard.check(False)


def test_backup(tmp_path, monkeypatch):
    from zipfile import ZipFile

    for attr, path in dict(
        ROOT=tmp_path,
        OUT=tmp_path / "outputs",
        STATE=tmp_path / "outputs" / "risk_suite",
    ).items():
        monkeypatch.setattr(cfg, attr, path)
    cfg.OUT.mkdir()
    (tmp_path / ".env").write_text("secret")
    (tmp_path / "main.py").write_text("original")
    (cfg.OUT / "india_rag.json").write_text("{}")
    guard.backup()
    guard.backup()
    paths = list(cfg.STATE.glob("*.zip"))
    assert len(paths) == 2
    with ZipFile(paths[0]) as z:
        assert set(z.namelist()) == {"main.py", "outputs/india_rag.json"}
        assert z.read("main.py") == b"original"
