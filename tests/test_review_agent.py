"""Real graph and CLI tests. No network, real credentials or large models required."""

import json
import sys
from pathlib import Path

import pytest
from scripts.review_agent import main
from src.disclosure_tool import CLASSES, MODEL, check_export, checked_classifier
from src.financial_workflow import COMPANIES, METRICS
from src.review_agent import build_agent, read_metric, validate_choice


def save(path, data):
    Path(path).write_text(json.dumps(data), encoding="utf-8")


@pytest.fixture
def reports(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("outputs").mkdir()
    for market, (name, company, ref) in COMPANIES.items():
        data = {
            "company": company,
            "market": market,
            "source_reference": ref,
            "financials": {"2024": {}},
            "metrics": {
                k: {"status": "analyzed", "value": v}
                for k, v in zip(METRICS, [4.7, 17.08, 0, 2.31, 12.21])
            },
            "risk_findings": {k: {"status": "not_flagged"} for k in METRICS},
        }
        save("outputs/" + name, data)
        row = {
            "id": market + "-0001",
            "market": market,
            "company": company,
            "year": 2024,
            "source_url": "https://example.org/report",
            "location": "page 38",
            "text": "A neutral example.",
        }
        save(
            "outputs/" + market + "_rag.json",
            {
                "market": market,
                "question": "What are the revenue sources?",
                "evidence": [row],
            },
        )
    return tmp_path


def never(*args):
    raise AssertionError("Unexpected model invocation")


def call(
    task="screen", market="india", request="", folder=None, planner=never, loader=never
):
    graph = build_agent(folder=folder, planner=planner, loader=loader)
    return graph.invoke({"market": market, "task": task, "request": request})["result"]


def test_screen(reports):
    assert call()["trace"] == ["plan", "snapshot", "screen", "finish"]


@pytest.mark.parametrize(
    "task,value",
    [
        ("revenue_growth", 4.7),
        ("debt_ratio", 0),
        ("current_ratio", 2.31),
        ("cash_flow_growth", 12.21),
        ("profit_margin", 17.08),
    ],
)
def test_metric_task(reports, task, value):
    r = call(task)
    assert r["status"] == "metric_found" and r["value"] == value


@pytest.mark.parametrize("value", [None, False, "0", float("nan"), float("inf")])
def test_invalid_number(value):
    data = {"metrics": {METRICS[0]: {"status": "analyzed", "value": value}}}
    assert read_metric(data, "revenue_growth")["status"] == "unavailable"


def test_planner_choice(reports):
    result = call(
        "", request="Read current ratio", planner=lambda req: {"task": "current_ratio"}
    )
    assert result["value"] == 2.31 and result["selection"] == "assisted"


@pytest.mark.parametrize(
    "invalid", [{"task": "delete"}, {"task": "screen", "path": "bad"}, None]
)
def test_planner_output(invalid):
    with pytest.raises(ValueError):
        validate_choice(invalid)


@pytest.mark.parametrize(
    "request_text", ["Annual sales in FY2035?", "Apple revenue growth", " "]
)
def test_scope_before_network(request_text):
    assert call("", request=request_text)["status"] == "unsupported"


def test_manual_preserves_source(reports):
    row = call("disclosures", "us")["reviews"][0]
    assert row["company"] == "Apple Inc." and row["id"] == "us-0001"
    assert row["suggestion"] is None and row["status"] == "needs_human_review"


@pytest.mark.parametrize("change", ["future", "empty", "abstained"])
def test_skip_classification(reports, change):
    path = Path("outputs/india_rag.json")
    r = json.loads(path.read_text())
    if change == "future":
        r["question"] = "FY2035 sales?"
    if change == "empty":
        r["evidence"] = []
    if change == "abstained":
        r["answer"] = {"result": {"status": "insufficient_evidence"}}
    save(path, r)
    assert call("disclosures", folder="fake")["status"] == "insufficient_evidence"


@pytest.mark.parametrize("key", ["location", "source_url", "company", "year"])
def test_bad_source(reports, key):
    path = Path("outputs/india_rag.json")
    r = json.loads(path.read_text())
    del r["evidence"][0][key]
    save(path, r)
    with pytest.raises(ValueError):
        call("disclosures", folder="fake")


@pytest.mark.parametrize("label", ["liquidity", None, "insufficient_evidence"])
def test_draft_only(reports, label):
    class Fake:
        def predict(self, text):
            return label

    result = call(
        "disclosures", folder="fake", loader=lambda *a: (Fake(), {"matched": 25})
    )
    row = result["reviews"][0]
    assert row["suggestion"] == label and row["status"] == "needs_human_review"
    assert row["model_status"] == ("draft" if label else "too_long")
    assert "flags" not in result


def test_check_export_rejects_repeated_adapter(reports):
    save(
        "experiment.json",
        {
            "model_id": MODEL,
            "mode": "lora",
            "labels": CLASSES,
            "revision": "0" * 40,
            "instruction": "test",
            "selected_epoch": 1,
        },
    )
    save("verification.json", {"adapter_count": 2})
    Path("adapter").mkdir()
    save("adapter/adapter_config.json", {})
    with pytest.raises(ValueError, match="verification"):
        check_export(Path("."))


def test_disagreement_skips_automatic_use(reports, monkeypatch):
    monkeypatch.setattr(
        "src.disclosure_tool.check_export", lambda folder: {"revision": "test"}
    )
    rows = [
        {"id": i, "split": "test", "text": str(i), "label": "legal"} for i in range(25)
    ]
    Path("risk_passages_v1.jsonl").write_text("\n".join(map(json.dumps, rows)))
    save(
        "test_predictions.json",
        {
            "tuned": [
                {"id": i, "text": str(i), "expected": "legal", "predicted": "legal"}
                for i in range(25)
            ]
        },
    )

    class Fake:
        def predict(self, text):
            return "reporting" if text == "1" else "legal"

    with pytest.raises(ValueError, match="CPU labels differ"):
        checked_classifier(".", factory=lambda *a: Fake())


def test_cli_keeps_inputs(reports, monkeypatch):
    before = Path("outputs/india_rag.json").read_bytes()
    monkeypatch.setattr(
        sys, "argv", ["review_agent", "--market", "india", "--task", "disclosures"]
    )
    assert main() == 0 and main() == 0
    assert len(list(Path("outputs/agent_reviews").glob("*.json"))) == 2
    assert before == Path("outputs/india_rag.json").read_bytes()


def test_gemini_routes_only_request(reports, monkeypatch):
    from types import SimpleNamespace

    from src.review_agent import gemini_plan

    def simulated(prompt, schema, validate):
        assert "current ratio" in prompt
        assert "2.31" not in prompt and "A neutral example" not in prompt
        assert "current_ratio" in schema["properties"]["task"]["enum"]
        return {
            "status": "generated_unverified",
            "result": validate({"task": "current_ratio"}),
        }

    monkeypatch.setitem(
        sys.modules, "src.llm_client", SimpleNamespace(generate_structured=simulated)
    )
    result = call("", request="FY2024 current ratio", planner=gemini_plan)
    assert result["value"] == 2.31


def test_gemini_failure_stops(reports, monkeypatch):
    from types import SimpleNamespace

    from src.review_agent import gemini_plan

    monkeypatch.setitem(
        sys.modules,
        "src.llm_client",
        SimpleNamespace(generate_structured=lambda *args: {"status": "failed"}),
    )
    with pytest.raises(ValueError, match="No valid"):
        call("", request="Check all metrics", planner=gemini_plan)
