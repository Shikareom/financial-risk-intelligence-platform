"""M8. Separate deterministic guard tests from independently annotated outcomes."""

from collections import Counter
from pathlib import Path
from statistics import mean
import json, time
from .legacy.checks import audit, identity, ISSUERS, safe_source
from .legacy.evaluate import run
from . import config as cfg


def fraction(a, b):
    return round(a / b, 5) if b else None


def average(values):
    return round(mean(values), 5) if values else None


def score(rows):
    """Each row contains one saved response, a gold passage ID set and optional human labels."""
    recalls = []
    reciprocal = []
    abstain = []
    answerable = []
    supported = []
    hit = 0
    total = 0
    details = []
    seen = set()
    for row in rows:
        key = row["id"]
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("Use unique IDs.")
        seen.add(key)
        report = row["report"]
        market = row["market"]
        if market not in ("india", "us") or report.get("market") != market:
            raise ValueError("Invalid case market.")
        if not isinstance(row["relevant_ids"], list):
            raise ValueError("Expected a list of relevant IDs.")
        gold = set(row["relevant_ids"])
        if not all(isinstance(g, str) and g.startswith(market + "-") for g in gold):
            raise ValueError("Invalid expected ID.")
        a = audit(report, market)
        status = a["status"]
        ranked = []
        for x in (report.get("evidence") or [])[:5]:
            valid = (
                isinstance(x, dict)
                and isinstance(x.get("id"), str)
                and x.get("market") == market
                and x.get("year") == 2024
                and identity(x.get("company")) == identity(ISSUERS[market][0])
                and safe_source(x.get("source_url"), market)
                and isinstance(x.get("text"), str)
                and x["text"].strip()
            )
            ranked.append(x["id"] if valid else None)
        if gold:
            recalls.append(len(set(ranked) & gold) / len(gold))
            reciprocal.append(
                next((1 / i for i, g in enumerate(ranked, 1) if g in gold), 0)
            )
        if row["expected"] == "abstain":
            abstain.append(int(status == "abstained"))
        elif row["expected"] == "answer":
            answerable.append(int(status == "review"))
        else:
            raise ValueError("Expected answer or abstain.")
        labels = row.get("claim_supported", [])
        raw = ((report.get("answer") or {}).get("result") or {}).get("claims", [])
        if not isinstance(raw, list):
            raw = []
        if not isinstance(labels, list):
            raise ValueError("Labels should be a list.")
        if labels and (
            len(labels) != len(raw) or not all(type(x) == bool for x in labels)
        ):
            raise ValueError(
                "Label every claim with a Boolean or leave the list empty."
            )
        supported.extend(labels)
        total += len(raw)
        hit += a["hits"]
        details.append(
            dict(id=key, status=status, quote_matches=a["hits"], claims=len(raw))
        )
    return {
        "cases": len(details),
        "retrieval_cases": len(recalls),
        "recall_at_5": average(recalls),
        "mrr_at_5": average(reciprocal),
        "citation_match_rate": fraction(hit, total),
        "claims": total,
        "abstention_cases": len(abstain),
        "correct_abstention_rate": average(abstain),
        "answerable_cases": len(answerable),
        "answerable_review_rate": average(answerable),
        "human_labelled_claims": len(supported),
        "unsupported_claim_rate": average([int(not x) for x in supported]),
        "details": details,
    }


def classifier():
    p = cfg.MODELS / "test_predictions.json"
    if not p.is_file():
        return {"status": "no_export"}
    try:
        saved = json.loads(p.read_text(encoding="utf-8-sig"))
        metrics = {}
        reference = None
        for model in ("tfidf", "base", "tuned"):
            rows = saved[model]
            labels = {
                "liquidity",
                "concentration",
                "legal",
                "reporting",
                "insufficient_evidence",
            }
            if len(rows) != 25 or len({r["id"] for r in rows}) != 25:
                raise ValueError()
            if not all(
                r["expected"] in labels and r["predicted"] in labels for r in rows
            ):
                raise ValueError()
            truth = [r["expected"] for r in rows]
            pred = [r["predicted"] for r in rows]
            signature = [(x["id"], x["expected"]) for x in rows]
            if reference is not None and reference != signature:
                raise ValueError()
            reference = signature
            yes = Counter(g for g, v in zip(truth, pred) if g == v)
            if set(truth) != labels:
                raise ValueError()
            neutral = "insufficient_evidence"
            metrics[model] = dict(
                n=len(rows),
                accuracy=fraction(sum(yes.values()), len(rows)),
                macro_f1=average(
                    [2 * yes[k] / (truth.count(k) + pred.count(k)) for k in labels]
                ),
                false_alerts=truth.count(neutral) - yes[neutral],
                neutral_count=truth.count(neutral),
            )
        return {"status": "saved_predictions_only", "models": metrics}
    except (ValueError, TypeError, KeyError, OSError):
        return {"status": "invalid_export"}


def evaluate(path=None):
    t = time.perf_counter()
    checks = run()
    if path is None:
        path = cfg.BASE / "fixtures.jsonl"
    rows = [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]
    if not rows:
        raise ValueError("Empty evaluation file.")
    return dict(
        source="worked_examples"
        if Path(path).resolve() == (cfg.BASE / "fixtures.jsonl").resolve()
        else "custom_cases",
        guard_passes=sum(x["passed"] for x in checks),
        guard_count=len(checks),
        checks=checks,
        rag=score(rows),
        classifier=classifier(),
        elapsed_ms=round(1000 * (time.perf_counter() - t), 3),
    )
