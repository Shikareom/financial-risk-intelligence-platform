"""Exercise the real graph with local fixtures and deterministic stand-ins for RAG and Gemini."""
import json
from pathlib import Path
import sys

import pytest

from src.financial_workflow import build_workflow, COMPANIES, METRICS
from scripts.run_workflow import main


@pytest.fixture
def reports(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("outputs").mkdir()
    for market, (filename, company, reference) in COMPANIES.items():
        findings = {name: {"status": "not_flagged"} for name in METRICS}
        if market == "us":
            findings[METRICS[3]]["status"] = "review"
        report = {"company": company, "market": market, "source_reference": reference,
                  "risk_findings": findings, "financials": {"2024": {}}}
        (Path("outputs") / filename).write_text(json.dumps(report), encoding="utf-8")


def never(*args):
    pytest.fail("Unexpected call to a tool")


def evidence(market, question):
    return [{"id": market+"-0001", "market": market, "company": COMPANIES[market][1],
             "year": 2024, "text": "Sample software revenue passage.",
             "source_url": "sample-source", "location": "PDF page 38"}]


def invoke(search=evidence, generate=never, **kwargs):
    state = {"market": "india", "question": "What was reported?", "use_llm": False}
    state.update(kwargs)
    return build_workflow(search, generate).invoke(state, config={"recursion_limit":10})


def test_screen_only(reports):
    run = invoke(never, question="")
    assert run["trace"] == ["load_report","screen","finish"]
    assert run["status"] == "screen_only"
    assert run["flags"] == [] and run["missing"] == []


def test_flag_preserved(reports):
    run = invoke(never, market="us", question="")
    assert run["flags"] == ["Current Ratio (x)"]


def test_missing_metric(reports):
    path = Path("outputs/infosys_analysis.json")
    data = json.loads(path.read_text())
    del data["risk_findings"][METRICS[0]]
    path.write_text(json.dumps(data))
    assert invoke(never,question="")["missing"] == [METRICS[0]]


def test_retrieve_without_gemini(reports):
    run = invoke()
    assert run["status"] == "retrieval_only" and len(run["evidence"]) == 1


def test_empty_retrieval(reports):
    run = invoke(lambda *_: [], use_llm=True)
    assert run["status"] == "insufficient_evidence" and "generate" not in run["trace"]


def test_missing_document(reports):
    def missing(*args):
        raise FileNotFoundError()
    run = invoke(missing, use_llm=True)
    assert run["status"] == "source_or_index_missing" and run["report"]["market"] == "india"


@pytest.mark.parametrize("key,value",[("company","Apple Inc."),("market","us"),("year",2023)])
def test_mismatch_stops_before_generation(reports,key,value):
    def wrong(*args):
        return [{**evidence(*args)[0], key:value}]
    with pytest.raises(ValueError, match="Rejected"):
        invoke(wrong, use_llm=True)


@pytest.mark.parametrize("status",["answered","insufficient_evidence"])
def test_answer_route(reports,status):
    def reply(q, chunks):
        claims = [] if status == "insufficient_evidence" else [
            {"text":"Example only", "chunk_id":chunks[0]["id"], "quote":chunks[0]["text"]}]
        return {"status":"generated_unverified", "result":{"status":status, "claims":claims}}
    run = invoke(generate=reply,use_llm=True)
    assert run["trace"] == ["load_report","screen","search","generate","finish"]
    assert run["status"] == ("needs_human_review" if status=="answered" else status)


def test_api_failure_keeps_evidence(reports):
    run = invoke(generate=lambda *_: {"status":"failed","reason":"simulated"},use_llm=True)
    assert run["status"]=="failed" and run["evidence"]


def test_colab_matches_exact_text_only(reports):
    r = evidence("india","")[0]
    queue = {"chunk_id":r["id"],"source":r["source_url"],"company":r["company"],
             "year":2024,"location":r["location"],"text":r["text"],"proposed_label":"insufficient_evidence"}
    path = Path("queue.json")
    path.write_text(json.dumps([queue]))
    assert len(invoke(review_queue=str(path))["suggestions"])==1
    queue["text"]="Changed text"
    path.write_text(json.dumps([queue]))
    assert invoke(review_queue=str(path))["suggestions"] == []


def test_cli_preserves_existing_reports(reports,monkeypatch):
    old = Path("outputs/infosys_analysis.json").read_bytes()
    monkeypatch.setattr(sys,"argv",["run_workflow","--market","india"])
    assert main() == 0
    assert main() == 0
    assert len(list(Path("outputs/workflows").glob("india_*.json"))) == 2
    assert Path("outputs/infosys_analysis.json").read_bytes()==old


def snapshot(status="answered"):
    data = {"market":"india", "question":"What are the major revenue sources?",
            "evidence":evidence("india",""), "answer":{"result":{"status":status, "claims":["stale text"]}}}
    Path("outputs/india_rag.json").write_text(json.dumps(data))
    return data


def test_replay_offline(reports):
    row = snapshot()
    state = invoke(never, never, saved_rag=True, question="")
    assert state["trace"] == ["load_report", "screen", "replay", "finish"]
    assert state["question"] == row["question"]
    assert state["status"] == "saved_evidence_only"
    assert "stale text" not in json.dumps(state)


def test_preserve_abstention_on_replay(reports):
    snapshot("insufficient_evidence")
    state = invoke(never, never, saved_rag=True, question="", review_queue="no_queue_needed.json")
    assert state["status"] == "insufficient_evidence" and state["suggestions"] == []


def test_replay_blocks_mixed_market(reports):
    doc = snapshot()
    doc["evidence"][0]["market"]="us"
    Path("outputs/india_rag.json").write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="mismatched"):
        invoke(never, never, saved_rag=True, question="")


def test_replay_cli(reports,monkeypatch):
    doc = snapshot()
    monkeypatch.setattr(sys,"argv",["run_workflow","--market","india","--saved-rag"])
    assert main()==0
    assert json.loads(Path("outputs/india_rag.json").read_text()) == doc


def test_replay_does_not_call_gemini(reports):
    with pytest.raises(ValueError, match="offline"):
        invoke(never, never, saved_rag=True, question="", use_llm=True)


def test_replay_applies_draft_label_only(reports):
    source = snapshot()["evidence"][0]
    queue = {"chunk_id":source["id"],"company":source["company"],"year":source["year"],
             "source":source["source_url"],"text":source["text"],"location":source["location"],
             "status":"needs_human_review","proposed_label":"liquidity"}
    Path("queue.json").write_text(json.dumps([queue]))
    state = invoke(never, never, saved_rag=True, question="", review_queue="queue.json")
    assert state["suggestions"][0]["status"] == "needs_human_review"
    assert state["flags"] == []
