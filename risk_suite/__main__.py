"""Run from the project root using python -m risk_suite."""

import argparse, json, os, subprocess, sys
from pathlib import Path
from uuid import uuid4
from . import config as cfg, bridge, guard

home = Path(os.getenv("LOCALAPPDATA", Path.home())) / "FinancialRiskSuiteV1"
exe = home / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def command(args):
    return subprocess.call(list(map(str, args)), cwd=cfg.ROOT)


def setup(ui):
    if not exe.exists():
        if home.exists():
            raise SystemExit(
                f"Inspect the incomplete environment at {home}. No files replaced."
            )
        if command([sys.executable, "-m", "venv", home]):
            raise SystemExit("Could not create suite environment.")
    for name in ["requirements.txt"] + (["requirements-streamlit.txt"] if ui else []):
        if command([exe, "-m", "pip", "install", "-r", cfg.BASE / name]):
            raise SystemExit("Install failed. Check Python version and network.")
    return command([exe, "-m", "pip", "check"])


def capture(a):
    path = cfg.OUT / (a.market + "_rag.json")
    row = dict(
        id=a.id,
        market=a.market,
        expected=a.expected,
        relevant_ids=a.gold,
        report=json.loads(path.read_text(encoding="utf-8-sig")),
        claim_supported=[v == "yes" for v in a.support],
    )
    from .evaluation import score

    dest = cfg.STATE / "cases.jsonl"
    previous = (
        [
            json.loads(l)
            for l in dest.read_text(encoding="utf8").splitlines()
            if l.strip()
        ]
        if dest.exists()
        else []
    )
    score(previous + [row])
    print("Current saved question:", row["report"].get("question"))
    if (
        input("Append this saved answer and the supplied labels? Type YES: ").strip()
        != "YES"
    ):
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("a", encoding="utf8") as f:
        f.write(json.dumps(row) + "\n")
    print("Appended to", dest)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for key in (
        "backup",
        "before",
        "verify",
        "doctor",
        "setup",
        "setup-ui",
        "test",
        "streamlit",
        "smoke",
    ):
        sub.add_parser(key)
    ev = sub.add_parser("evaluate")
    ev.add_argument("--cases", type=Path)
    cap = sub.add_parser("capture")
    cap.add_argument("--market", choices=["india", "us"], required=True)
    cap.add_argument("--id", required=True)
    cap.add_argument("--expected", choices=["answer", "abstain"], required=True)
    cap.add_argument("--gold", nargs="*", default=[])
    cap.add_argument("--support", nargs="*", choices=["yes", "no"], default=[])
    accept = sub.add_parser("accept")
    accept.add_argument("--local", action="store_true")
    accept.add_argument("--gemini", action="store_true")
    serve = sub.add_parser("serve")
    serve.add_argument("--tools", action="store_true")
    serve.add_argument("--gemini", action="store_true")
    a = parser.parse_args()
    if a.cmd == "backup":
        return guard.backup()
    if a.cmd in ("before", "verify"):
        return guard.check(a.cmd == "before")
    if a.cmd == "doctor":
        print(
            json.dumps(
                dict(
                    root=str(cfg.ROOT),
                    suite_python=exe.is_file(),
                    project=str(cfg.PROJECT_PYTHON),
                    classifier=str(cfg.CPU_PYTHON),
                    key_in_shell=bool(os.getenv("GEMINI_API_KEY", "").strip()),
                    **bridge.available(),
                ),
                indent=2,
            )
        )
        return
    if a.cmd.startswith("setup"):
        return setup(a.cmd == "setup-ui")
    if a.cmd == "accept":
        from .acceptance import run

        return run(a.gemini, a.local)
    if a.cmd == "capture":
        return capture(a)
    if a.cmd == "evaluate":
        from .evaluation import evaluate

        result = evaluate(a.cases)
        cfg.STATE.mkdir(parents=True, exist_ok=True)
        dest = cfg.STATE / ("eval-" + uuid4().hex[:12] + ".json")
        with dest.open("x", encoding="utf8") as f:
            json.dump(result, f, indent=2)
        print(json.dumps({k: v for k, v in result.items() if k != "checks"}, indent=2))
        print("Saved", dest)
        return int(result["guard_passes"] != result["guard_count"])
    if (
        exe.exists()
        and Path(sys.prefix).resolve() != home.resolve()
        and os.getenv("RISK_USE_CURRENT") != "1"
    ):
        return command([exe, "-m", "risk_suite", *sys.argv[1:]])
    if a.cmd == "test":
        return command(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "risk_suite/tests/suite_checks.py",
                "risk_suite/tests/previous_checks.py",
                "risk_suite/tests/acceptance_checks.py",
            ]
        )
    if a.cmd == "streamlit":
        return command(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                "risk_suite/ui/analyst.py",
                "--server.address=127.0.0.1",
                "--server.port=8501",
                "--browser.gatherUsageStats=false",
            ]
        )
    if a.cmd == "smoke":
        import httpx

        with httpx.Client(
            base_url="http://127.0.0.1:8787", trust_env=False, timeout=10
        ) as c:
            for path in (
                "/health",
                "/ready",
                "/api/reports/revenue",
                "/api/reports/future",
                "/api/evaluation",
                "/metrics",
                "/",
            ):
                r = c.get(path)
                r.raise_for_status()
                print(path, r.status_code)
        return
    if a.gemini and not a.tools:
        parser.error("--gemini requires --tools")
    os.environ.update(
        RISK_TOOLS=str(int(a.tools)), RISK_ALLOW_GEMINI=str(int(a.gemini))
    )
    import uvicorn

    uvicorn.run("risk_suite.service:app", host="127.0.0.1", port=8787, access_log=False)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, ImportError) as exc:
        print("Check setup, file paths and format.", type(exc).__name__, str(exc)[:200])
        sys.exit(1)
