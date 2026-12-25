# Financial Risk Intelligence Platform · Live tool monitoring

Copy the risk_watch folder beside risk_suite in the existing project. Run from the project root in VS Code with .venv active. This extension leaves your existing code, reports, database and Compose files intact. It assumes the original service is on port 8787, your review container uses port 8788 via risk_suite/compose.local.yaml, and Prometheus is on 9090.

## How it works

The launcher runs the original FastAPI app through the same suite environment. It wraps calls to the existing tool bridge in memory. Each completed call records its allowed task name, a restricted outcome code and elapsed seconds. This duration includes starting the worker, dependencies, loading any model, retrieval or provider time inside the worker. It excludes rendering, the final SQL insert and browser transport. Calls rejected before the bridge can still count as HTTP errors.

Every five seconds the launcher writes aggregate metrics to outputs/risk_watch/live.prom. It never adds questions, financial passages, answer text, job IDs, credentials or exception messages to the metrics. Keep that folder dedicated to metrics. The new container reads only that folder and the exporter script, with no host port published. Prometheus reads it every 15 seconds. The exporter returns 503 after 45 seconds without fresh data. A down target means the metrics path needs investigation. Use /ready on the actual application to check its database.

## Setup on Windows

1. Terminal 1 only — stop the original FastAPI process using Ctrl+C. Leave Streamlit in Terminal 2 running. Launch the monitored backend.

```powershell
python -m dotenv -f .env run -- python -m risk_watch serve --tools --gemini
```

2. Terminal 3 — confirm the snapshot exists. Then add the overlay to your existing Compose settings. Use this argument list for future local Compose changes while monitoring both APIs. Recreate this variable if you reopen Terminal 3.

```powershell
Test-Path .\outputs\risk_watch\live.prom
$watchArgs = @("--env-file", ".env", "-f", "risk_suite/compose.yaml", "-f", "risk_suite/compose.local.yaml", "-f", "risk_watch/compose.watch.yaml", "--profile", "monitoring")
docker compose @watchArgs config --quiet
```

Wait for True and a successful configuration check. Do not show an expanded configuration in screenshots. It can contain secrets.

3. Terminal 3 — start the exporter and update Prometheus without restarting the database or review API.

```powershell
docker compose @watchArgs up -d --no-deps ai-metrics prometheus
```

4. Browser — use the Windows dashboard at http://127.0.0.1:8787. Under Project tools run Infosys, Current ratio. Wait about 30 seconds. Terminal 3 — run the read-only checks.

```powershell
python -m risk_watch check
```

The check compares job IDs from the last five Indian jobs in the two APIs. It expects the same FY2024 Infosys ratio job with value 2.31. It checks tools mode, PostgreSQL readiness, both Prometheus targets and the current-ratio timer. Run a fresh current ratio job if the earlier one is no longer in the latest five. Prometheus can take an extra scrape interval to catch up. The verification command makes no model requests.

## Explore at http://127.0.0.1:9090/query

Use one query at a time.

| Query | Meaning |
|---|---|
| `up{job=~"risk-api|risk-ai"}` | Both monitored targets should have value 1. |
| `risk_tool_last_seconds{job="risk-ai"}` | Latest execution duration per tool since launch. |
| `risk_tool_calls_total{job="risk-ai"}` | Completed tool attempts by task and outcome, including exceptions. |
| `risk_tool_seconds_total{job="risk-ai"} / on(task) sum by(task) (risk_tool_calls_total{job="risk-ai"})` | Mean elapsed seconds per task in this one-instance deployment. |
| `financial_p95_ms{job="risk-api"}` | Mixed HTTP request latency for the Docker review service. |
| `financial_p95_ms{job="risk-ai"}` | Mixed HTTP request latency for the Windows service. |

Run Search the local filings or Classify saved disclosures to see retrieval and classifier times. A Gemini task is optional and can use quota. The timer covers the complete bridge operation. Never report an HTTP p95 as a language model benchmark. Counters reset with each Windows API restart. A request for an unsupported year can legitimately return insufficient_evidence.

## Troubleshooting

- Terminal 3 — check the original 4xx status and route with `docker compose @watchArgs logs --tail 500 api | Select-String '"status": 4[0-9][0-9]'`. A missing record can mean the container was recreated or the relevant logs are older.
- Terminal 3 — check config and startup errors using `docker compose @watchArgs logs --tail 30 ai-metrics prometheus`. Keep logs containing sensitive data private. A stale snapshot can mean Terminal 1 stopped, the project path is different or Docker cannot access the bind mount.
- Terminal 3 — run the extension checks in an isolated test database using `& "$env:LOCALAPPDATA\FinancialRiskSuiteV1\Scripts\python.exe" -m risk_watch.checks`. Tests use a simulated tool, a temporary SQLite database and the real local service routes.

## Roll back only the monitoring extension

In Terminal 3 with the same watchArgs variable, stop the exporter and restore the original Prometheus configuration.

```powershell
docker compose @watchArgs stop ai-metrics
docker compose --env-file .env -f risk_suite/compose.yaml -f risk_suite/compose.local.yaml --profile monitoring up -d --no-deps --force-recreate prometheus
```

In Terminal 1 press Ctrl+C and return to the original backend with `python -m dotenv -f .env run -- python -m risk_suite serve --tools --gemini`. The original Python files, PostgreSQL and review service are unchanged. Keep all volumes.

## Verification scope

The Python extension was exercised with the supplied application, controlled tool calls, temporary SQLite storage and a local HTTP exporter. Windows Docker Desktop, the user's live PostgreSQL database and language model timings require the on-machine checks above.
