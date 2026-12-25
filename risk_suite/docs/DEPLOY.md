# M9–M12 · Database, deployment and operations

Use this after START_HERE.md. Keep the service on your laptop or a private host. The local API is designed for one trusted analyst. The custom header limits browser form submissions. Anyone with local access could still use the service. There is no user authentication or role separation.

## 1. Choose how to run the processes

| Mode | Review database | Project capabilities |
|---|---|---|
| Windows Python with both project environments | SQLite by default | Full project tools, local adapter, retrieval and optional Gemini. |
| Windows Python plus Docker PostgreSQL | PostgreSQL | Same full local functionality with a persistent server database. Use this for the full demonstration. |
| Docker API plus PostgreSQL | PostgreSQL | Review saved reports, citations, examples, decisions, export, monitoring and API. The image deliberately contains no private code, credentials, indexes, weights or Windows interpreters. |
| Private VM running the project directly | PostgreSQL | Full tools when the VM has the complete project, dependencies, models and configured credentials. |

The two databases stay separate. Existing SQLite decisions remain under outputs/risk_suite/analyst.sqlite3. Older risk_demo history stays under outputs/workbench. Switching backends does not copy or delete those histories. The PostgreSQL application table is risk_events_v1. Records include notes, excerpts and tool outputs. Keep all three stores private.

## 2. Start PostgreSQL for the full local application

Stop the previous API with Ctrl+C. Open Docker Desktop with Linux containers enabled. Use the project terminal. If Docker is unavailable, continue testing locally and mark container deployment pending.

```powershell
docker version
docker compose version
$compose = ".\risk_suite\compose.yaml"
$dbSecret = Read-Host "Database password from password manager" -AsSecureString
$env:RISK_DB_PASSWORD = ([System.Net.NetworkCredential]::new("", $dbSecret)).Password
Remove-Variable dbSecret
if ($env:RISK_DB_PASSWORD -notmatch '^[A-Za-z0-9_-]{24,}$') { throw "Use at least 24 random URL-safe characters" }
docker compose -f $compose config --quiet
docker compose -f $compose up -d --wait db
docker compose -f $compose ps
$env:RISK_DATABASE_URL = "postgresql://analyst:$($env:RISK_DB_PASSWORD)@127.0.0.1:55432/analyst"
python -m risk_suite serve --tools --gemini
```

Use a unique random password made from letters, numbers, underscores and hyphens. Keep it in a password manager. Use the **same password** every time you restart with this volume. Changing the variable does not reset the database password. Do not print the expanded Compose configuration. If this is a new terminal you must set the Gemini key again before starting the API.

From another activated project terminal, run the following checks.

```powershell
Invoke-RestMethod http://127.0.0.1:8787/ready
python -m risk_suite smoke
python -m risk_suite streamlit
```

Look for ready True and database PostgreSQL. Save one decision. Restart the API from the same terminal and verify the note is still there. Access the project tools from the dashboard. A tool job receives its own ID. Only the last five jobs per market appear for review. Use the download button to retain an export. Metric responses read the existing analysis JSON and do not recalculate the filing every time.

## 3. Build the Docker service and start monitoring

Stop the Python API first to free port 8787. Use the same PowerShell session where you set the database password. Docker reads the project outputs folder as read-only. If deploying elsewhere, create an outputs folder with only approved reports. Secrets, private backups and trained models should stay outside it on the host.

```powershell
docker compose -f $compose --profile monitoring up -d --build --wait
docker compose -f $compose --profile monitoring ps
python -m risk_suite smoke
Invoke-RestMethod http://127.0.0.1:8787/ready
(Invoke-WebRequest http://127.0.0.1:8787/metrics -UseBasicParsing).Content
docker compose -f $compose logs --tail 30 api
```

Open [Prometheus targets](http://127.0.0.1:9090/targets) and [alerts](http://127.0.0.1:9090/alerts). Wait for a scrape interval. The job risk-api should be UP. Try these queries separately.

| Query | Interpretation |
|---|---|
| up{job="risk-api"} | Whether the service can be scraped |
| financial_p95_ms | About 95% of the most recent 500 requests completed within this duration, in milliseconds |
| increase(financial_errors_5xx[5m]) | Estimated server failures over five minutes |
| financial_errors_4xx | Rejected requests, including input or permission problems |
| financial_tool_failures | Tool validation and execution failures tracked by the service |

The metrics are process-local. Scrapes and health requests also count. The API resets counters when restarted. The supplied rules flag unavailability, repeated errors and slow responses. Thresholds are starting values for this exercise. Prometheus displays alerts locally. External notifications require an Alertmanager destination. Check the source of a slow call before changing thresholds.

If startup fails, check that the previous service stopped and that Docker can access the folder. Check database readiness and logs. Avoid sharing connection strings or raw logs that contain sensitive values. To leave Docker and use the local service again, stop the stack without deleting volumes.

```powershell
docker compose -f $compose --profile monitoring down
Remove-Item Env:RISK_DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:RISK_DB_PASSWORD -ErrorAction SilentlyContinue
```

To return to the full Windows tool set backed by PostgreSQL, use step 2 again. To use SQLite start the Windows API without RISK_DATABASE_URL. Do not use the volume removal option unless you intentionally want to destroy database history.

## 4. Add CI without touching existing workflows

In VS Code, copy **risk_suite/deploy/financial-risk-suite.yml.example** into **.github/workflows/financial-risk-suite.yml**. Create missing folders manually. Keep existing workflows there. If the name exists choose a new filename. The template checks the extension, its evaluation guards, PostgreSQL persistence, a Docker build and a running image. Keep your original M1–M7 tests in the existing workflow and run them locally as well. The new workflow cannot validate your local indexes, paid APIs or model files.

Use the public repository name **Financial Risk Intelligence Platform**. The following commands assume the exact new filename above. Review every staged path, especially because VS Code previously opened your home repository.

```powershell
git rev-parse --show-toplevel
git diff --cached --name-only
git check-ignore .env outputs/ risk_suite/.env
git status --short
python -m risk_suite verify
python -m pytest -q
python -m risk_suite test
git add -- risk_suite .github/workflows/financial-risk-suite.yml
git diff --cached --name-only
git diff --cached --stat
git diff --cached --check
```

Confirm that only intended paths are staged before committing. Do not stage private archives, keys, .env, model weights, output JSON, virtual environments or unrelated changes. Never use git add . in your home repository. If a generated cache appears, unstage that path using git restore --staged -- followed by that specific path. Review any existing staged work separately. If the preserved historical code has whitespace warnings, inspect those lines instead of replacing old code in bulk.

```powershell
git commit -m "Add financial review API, evaluation harness, analyst interfaces and deployment checks"
git remote -v
git branch --show-current
```

Push only after confirming the repository, branch and sharing permissions. On an already configured main branch the command is `git push origin main`. Confirm the Actions run is green. A successful commit on your laptop alone does not mean a public deployment.

## 5. Private delivery and rollback

This is an operator-controlled release. It needs a host that you control, SSH access, Docker with Compose, permission to publish a container and a protected GitHub environment. Hosting may cost money. No credentials or public endpoints are provisioned by the ZIP.

1. Use a private Linux host with Docker. Create ~/financial-risk/risk_suite and ~/financial-risk/outputs. Place compose.yaml and the deploy directory under risk_suite. Transfer only approved copies of the four project JSON files to outputs. For a cloud review host keep all other private output files off the machine.
2. In ~/financial-risk/risk_suite create a private .env containing only RISK_DB_PASSWORD with the unique URL-safe password described above. Restrict permissions with `chmod 600 .env`. Keep it outside Git. For private registry images authenticate Docker on this host using a read-only package credential. Never commit the token.
3. Configure a GitHub environment called private-review with RISK_HOST as the SSH user and host, RISK_KNOWN_HOSTS as a known-hosts line verified through your provider, and RISK_DEPLOY_KEY as a dedicated SSH private key. Restrict access and require a reviewer if available. The host's authorized keys must contain the matching public key. Keep database and API keys off the CI runner.
4. In GitHub Actions, choose Financial risk quality and delivery → Run workflow on main. With both switches off it runs checks only. Enable publish to build and push a commit-tagged review image to GHCR. Enable both publish and deploy only after the host is prepared. The deploy job pulls the selected image, waits for service health and calls /ready. The workflow requires package-write permission for its publishing job. Record the successful image tag and the previous tag.
5. Access the remote service from PowerShell through an SSH tunnel. Replace user@host with your account and server. Leave the tunnel open.

```powershell
ssh -N -L 8788:127.0.0.1:8787 user@host
```

Use [private review](http://127.0.0.1:8788) and [remote readiness](http://127.0.0.1:8788/ready). The review service and database are bound to loopback. Do not expose them publicly. On the VM, start monitoring with `docker compose --profile monitoring up -d --no-deps prometheus` after the service is running. For remote monitoring add another SSH forward from a local port to 127.0.0.1:9090.

**Rollback** — use the previous known-good image tag recorded at release time. Run the following on the Linux host after substituting the actual lowercase repository path and commit. The SQL dump can contain confidential reviews. Use a private directory, restrict access and test restoration on a separate database.

```bash
cd ~/financial-risk/risk_suite
umask 077
docker compose exec -T db pg_dump -U analyst -d analyst -Fc > "$HOME/review-$(date +%Y%m%d-%H%M%S).dump"
export RISK_IMAGE=ghcr.io/owner/repository/review:previous-commit
docker compose pull api
docker compose up -d --no-build --wait api
curl -fsS http://127.0.0.1:8787/ready
```

The deployment step supplies RISK_IMAGE for that release. Set it again to the active tag for subsequent manual Compose updates. Preserve matching Compose files and database backups for each release.

## 6. Full private deployment with live tools

The review image cannot use Windows virtual environments. For a full remote installation, provision a trusted private machine with the complete project in its own directory. Transfer the project via an approved private channel. Recreate both environments there. Keep real keys, model files, raw data and indexes outside any public repository. Use a project interpreter compatible with the original dependencies. On Linux the default project interpreter is .venv/bin/python. Specify RISK_CPU_PYTHON for a different classifier location.

Run the following on the private Linux machine from the complete project root. Use a secret manager or a private interactive session to supply the Gemini key and the database password. Stop any existing container on port 8787 before the last line. Use a matching set of raw files, indexes, adapter and validated outputs. A GPU training notebook does not need to run on the server.

```bash
export RISK_PROJECT_PYTHON="$PWD/.venv/bin/python"
export RISK_CPU_PYTHON="$HOME/FinancialRiskClassifierVenv/bin/python"
source .venv/bin/activate
python -m risk_suite doctor
python -m risk_suite setup-ui
python -m risk_suite test
python -m pytest -q
python -m risk_suite accept --gemini --local
docker compose -f risk_suite/compose.yaml up -d --wait db
export RISK_DATABASE_URL="postgresql://analyst:${RISK_DB_PASSWORD}@127.0.0.1:55432/analyst"
python -m risk_suite serve --tools --gemini
```

Verify that RISK_DB_PASSWORD is set in the shell even when Docker reads its own .env file. Use the SSH tunnel from step 5 and confirm /health shows tools and gemini_allowed. From a second terminal on the host, run the smoke check and optionally start the Streamlit client with a second tunnel forwarding 8501. Run the service under your approved process supervisor for persistence. This full installation is separate from the automated review-image deployment. Never start both API processes on the same port.

Before serving multiple users, add identity and access control, TLS, per-user data isolation, rate and spending limits, audit retention, secret rotation, concurrency and load tests, and a tested restore process. Review filing licences and provider data handling before sending any confidential material. A single-user portfolio release cannot establish readiness for regulated production use.
