"""The acceptance command must never quietly mark a missing external check as passed."""

from risk_suite import acceptance, config, bridge, worker
import json
import pytest


@pytest.mark.parametrize(
    "enable_cloud,enable_local,count",
    [(False, False, 7), (True, False, 11), (True, True, 14)],
)
def test_checks(tmp_path, monkeypatch, enable_cloud, enable_local, count):
    monkeypatch.setattr(config, "STATE", tmp_path)
    calls = []

    def fake(market, task, q, online):
        calls.append((market, task, online))
        if online:
            assert task in bridge.ONLINE
        return {"status": "failed"}

    monkeypatch.setattr(bridge, "call", fake)
    assert acceptance.run(enable_cloud, enable_local) == 1
    assert len(calls) == count
    assert (
        len(json.loads(next(tmp_path.glob("accept-*.json")).read_text())["checks"])
        == count
    )


def test_error_redaction(capsys, monkeypatch):
    from io import StringIO
    import sys

    monkeypatch.setattr(sys, "stdin", StringIO("{}"))

    def error(p):
        raise RuntimeError("SECRET")

    monkeypatch.setattr(worker, "run", error)
    worker.main()
    result = capsys.readouterr().out
    assert "problem" in result and "SECRET" not in result
