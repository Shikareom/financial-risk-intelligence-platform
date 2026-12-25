"""The only executable choices are the two project interpreters. No shell or user-selected paths."""

import os, subprocess, json
from . import config as cfg

TASKS = (
    "screen",
    "revenue_growth",
    "profit_margin",
    "debt_ratio",
    "current_ratio",
    "cash_flow_growth",
    "disclosures",
    "retrieve",
    "answer",
    "planner",
    "classify",
    "check_export",
    "check_cpu",
)
ONLINE = {"answer", "planner"}
NEED_QUESTION = {"retrieve", "answer", "planner"}
CPU = {"classify", "check_cpu"}


def available():
    return {
        "project_python": cfg.PROJECT_PYTHON.is_file(),
        "cpu_python": cfg.CPU_PYTHON.is_file(),
        "verified_export_files": all(
            (cfg.MODELS / p).is_file()
            for p in (
                "experiment.json",
                "verification.json",
                "test_predictions.json",
                "adapter/adapter_model.safetensors",
            )
        ),
        "modules": {
            s: (cfg.ROOT / "src" / (s + ".py")).is_file()
            for s in (
                "financial_metrics",
                "anomaly_model",
                "financial_workflow",
                "review_agent",
                "disclosure_tool",
                "retriever",
                "rag_engine",
                "llm_client",
            )
        },
        "reports": {
            name: (cfg.OUT / name).is_file()
            for name in (
                "infosys_analysis.json",
                "apple_analysis.json",
                "india_rag.json",
                "us_rag.json",
            )
        },
    }


def call(market, task, question="", online=False):
    if market not in {"india", "us"} or task not in TASKS:
        raise ValueError("Unknown market or task.")
    if task in ONLINE and not online:
        raise ValueError("Enable Gemini explicitly for this request.")
    if task in NEED_QUESTION and (not question.strip() or len(question) > 600):
        raise ValueError("Enter a question up to 600 characters.")
    interpreter = cfg.CPU_PYTHON if task in CPU else cfg.PROJECT_PYTHON
    if not interpreter.is_file():
        raise ValueError(
            "Missing interpreter. Run doctor and check the environment paths in the guide."
        )
    payload = json.dumps(
        dict(
            market=market, task=task, question=question if task in NEED_QUESTION else ""
        )
    )
    env = {
        k: v
        for k, v in os.environ.items()
        if k
        not in (
            "RISK_DATABASE_URL",
            "RISK_DB_PASSWORD",
            "PYTHONPATH",
            "PYTHONHOME",
            "VIRTUAL_ENV",
        )
    }
    env["PYTHONIOENCODING"] = "utf-8"
    if task not in ONLINE:
        env.pop("GEMINI_API_KEY", None)
        env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    try:
        p = subprocess.run(
            [str(interpreter), "-B", "-m", "risk_suite.worker"],
            input=payload,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=360 if task in CPU else 150,
            env=env,
            cwd=cfg.ROOT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise ValueError(
            "Tool timed out. Check the model cache and run the matching CLI independently."
        ) from None
    if p.returncode:
        raise ValueError(
            "The worker could not start. Check the selected interpreter and project root."
        )
    try:
        reply = json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise ValueError("Unexpected worker output. Check the project CLI.") from None
    if "problem" in reply:
        raise ValueError(reply["problem"])
    return reply
