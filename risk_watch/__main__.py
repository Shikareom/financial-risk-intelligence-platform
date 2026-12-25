"""Start the existing Windows backend with monitoring, or run read-only checks."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import build_opener, ProxyHandler
from urllib.parse import urlencode

LOCAL = build_opener(ProxyHandler({}))


def get(port, path):
    with LOCAL.open(f"http://127.0.0.1:{port}{path}", timeout=6) as response:
        return json.load(response)


def check():
    failures = []
    def report(label, value, ok):
        print("PASS" if ok else "CHECK", label, "-", value)
        if not ok:
            failures.append(label)
    for port, live in ((8787, True), (8788, False)):
        try:
            info = get(port, "/health")
            ready = get(port, "/ready")
            report(f"API {port}", f"database={ready.get('database')} tools={info.get('tools')}",
                   ready.get('database') == "PostgreSQL" and ready.get('ready') is True
                   and info.get('tools') is live)
        except (OSError, ValueError) as exc:
            report(f"API {port}", type(exc).__name__, False)
    try:
        def ratios(port):
            return {j["id"] for j in get(port, "/api/jobs/india")
                    if j.get("action") == "current_ratio"
                    and j["result"].get("status") == "metric_found"
                    and j["result"].get("value") == 2.31}
        shared = ratios(8787) & ratios(8788)
        report("Shared Infosys 2.31 job", "same ID in both APIs" if shared else "run Current ratio on 8787", bool(shared))
    except (OSError, ValueError, KeyError) as exc:
        report("Shared database", type(exc).__name__, False)
    try:
        targets = get(9090, "/api/v1/targets?state=active")["data"]["activeTargets"]
        for name in ("risk-api", "risk-ai"):
            states = [item["health"] for item in targets if item["labels"].get("job") == name]
            report(name, ", ".join(states) or "missing", states == ["up"])
        q = 'risk_tool_last_seconds{job="risk-ai",task="current_ratio"}'
        result = get(9090, "/api/v1/query?" + urlencode({"query":q}))["data"]["result"]
        report("Observed tool time", (result[0]["value"][1]+" seconds") if result else "Run the tool and wait 30 seconds", bool(result))
    except (OSError, ValueError, KeyError) as exc:
        report("Prometheus", type(exc).__name__, False)
    return int(bool(failures))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    start = sub.add_parser("serve")
    start.add_argument("--tools", action="store_true")
    start.add_argument("--gemini", action="store_true")
    args = p.parse_args()
    if args.cmd == "check":
        return check()
    if args.gemini and not args.tools:
        p.error("--gemini requires --tools")
    from risk_suite.__main__ import exe, home
    if exe.is_file() and Path(sys.prefix).resolve() != home.resolve() and os.getenv("RISK_USE_CURRENT") != "1":
        return subprocess.call([str(exe), "-m", "risk_watch", *sys.argv[1:]])
    os.environ.update(RISK_TOOLS=str(int(args.tools)), RISK_ALLOW_GEMINI=str(int(args.gemini)))
    import uvicorn
    from risk_suite import service
    from .instrumentation import instrument
    uvicorn.run(instrument(service), host="127.0.0.1", port=8787, access_log=False)


if __name__ == "__main__":
    sys.exit(main())
