# Financial Risk Intelligence Platform
## Finish the build on Windows · M6 through M12

**Work in your existing project.** This is an extension for the code on your laptop. It includes the review service, browser dashboard, Streamlit client, RAG evaluation, agent connections, persistent decisions, monitoring, automated checks and delivery configuration. The separate recovery archive supplies the earlier notebooks and graph modules if any are missing.

The first goal is a working local review of your own Infosys and Apple files. The final goal is a recorded run of the live tools, classifier, database and private deployment. Only mark a section complete when you see its checkpoint. A local example on its own cannot prove that your project passed.

### Where each feature lives

| Milestone | Files | What to understand |
|---|---|---|
| M1–M5 on your laptop | main.py, src, scripts, data, tests, outputs | Python computes the figures. Risk rules screen them. The retriever looks up filing passages. Gemini can draft a response. |
| M6 and M6B | notebooks, data/training, models/disclosure_v1_verified | A LoRA adapter learns disclosure categories. Replaying labels checks that the model loads consistently. |
| M7A and M7B | src/financial_workflow.py, src/review_agent.py, src/disclosure_tool.py, scripts | LangGraph chooses a permitted route. The model can propose a task. Python reads the metric. |
| M8 | risk_suite/evaluation.py, fixtures.jsonl, legacy/checks.py, acceptance.py | Measure retrieval, citation matching, abstention and human judgments separately. |
| M9 | service.py, bridge.py, worker.py, store.py | FastAPI validates requests. Each tool uses its own Python environment. SQLite and PostgreSQL record decisions. |
| M10 | ui/dashboard.html and ui/analyst.py | Both interfaces use the same API. A review belongs to one report revision or one individual run. |
| M11 | Dockerfile, compose.yaml, deploy/financial-risk-suite.yml.example | Build an isolated service. Run tests before publishing. Keep remote data private. |
| M12 | deploy/prometheus.yml, alerts.yml, tests, guard.py | Watch failures, latency and readiness. Compare source files and save test evidence. |

## 1. Place one new folder

1. Download Financial_Risk_Platform_M8_M12.zip. Use **Extract All** into Downloads. Find the inner folder named **risk_suite** containing __main__.py.
2. Copy that one folder into the project beside **main.py**. The result should include `risk_suite/__main__.py`. If risk_suite already exists, compare the versions outside the project first. Cancel any replace prompt. Leave src, scripts, notebooks, risk_demo, models, data, tests and .venv untouched.
3. Open just the project folder in VS Code. Open **Terminal → New Terminal** and select PowerShell. Run one block at a time. Omit activation if your prompt already shows (.venv).

```powershell
Get-Location  # Confirm this terminal is at the repository root
.\.venv\Scripts\Activate.ps1
git rev-parse --show-toplevel
git status --short
Test-Path .\main.py
Test-Path .\risk_suite\__main__.py
python -m risk_suite before
python -m risk_suite backup
python -m risk_suite doctor
```

**Checkpoint** — both paths show True. Git must show the project folder. You have a separate Git repository at your home folder. Never click Stage All there. If activation is restricted, use `& .\.venv\Scripts\python.exe` instead of the word `python` in each command. No need to change PowerShell security settings.

The baseline hashes common source, notebook, workflow and training file types. It excludes the new suite, environments, models, raw and processed data, generated outputs and secrets. The private ZIP adds the four rolling report files if present. It does not back up your entire disk or Git history. Store it privately. Neither command replaces a prior backup. New records live under outputs/risk_suite.

**Doctor** lists files and interpreter paths. True means the file was found. It does not prove authentication, quality or a valid export. The suite interpreter may be false before setup.

## 2. Check the original code and fill missing prerequisites

```powershell
python -m pytest -q
python -m scripts.review_agent --market india --task current_ratio
python -m scripts.run_workflow --market india --saved-rag
python -m scripts.review_agent --market us --task disclosures
```

The first command is your existing independent test suite. Your previous 46 tests covered an earlier point in development. Its count can change. For your supplied Infosys report the explicit tool should show **metric_found** and **2.31**. Saved RAG uses the question already on disk. If that question is about FY2035, an abstention is appropriate.

**If M6/M7 files are missing**, extract Financial_Risk_M6_M7_Recovery.zip outside the project. If the inner folder is at Downloads/recovery, use the following commands. Adjust that file path if Windows created a second nested folder.

```powershell
python "$HOME\Downloads\recovery\copy_missing.py" .
python "$HOME\Downloads\recovery\copy_missing.py" . --apply
python -m pip show langgraph
```

The first run lists differences. The second only adds absent files, preserving existing edits. If LangGraph is missing, use `python -m pip install -r requirements-workflow.txt` in the original environment, then `python -m pip check`. Compare any different files using VS Code's Select for Compare and Compare with Selected. Keep both versions until the difference is understood. The recovery archive also contains the earlier M6B and M7 lessons. Recheck step 2 after recovery.

### Regenerate a report only when needed

The original commands below can update rolling JSON files. **Run the backup first.** Check that your raw filings, processed indexes and dependencies are available. Run the missing commands only. Set the key from step 4 before any --llm command. Those commands contact Gemini and can use quota. The original inspection and anomaly tools remain in scripts. The anomaly demo is separate from validated real-company anomaly detection.

```powershell
python main.py --market india
python main.py --market us
python -m scripts.rag_cli --market india --question "What are the major revenue sources?" --llm
python -m scripts.rag_cli --market us --question "What manufacturing and legal risks does Apple describe?" --llm
Get-ChildItem .\outputs\*.json
```

To generate the original AI summary as well, run `python main.py --market india --llm` or change india to us. The suite reads the existing analysis and RAG reports, and its tool runs store separate results. An India report needs Infosys Limited, FY2024 Ind AS. A US report needs Apple Inc. and accession 0000320193-24-000123. The application is scoped to these two FY2024 cases. It does not automatically ingest every Indian or US company.

## 3. Install the new modules and run M8

```powershell
python -m risk_suite setup-ui
python -m risk_suite doctor
python -m risk_suite test
python -m risk_suite evaluate
python -m risk_suite accept
python -m risk_suite verify
```

Setup creates a dedicated environment in %LOCALAPPDATA%\FinancialRiskSuiteV1. It installs both the API and Streamlit. `setup` alone installs only the API and test dependencies. All later commands find the new environment automatically. If pip reports a dependency conflict, keep your original .venv unchanged and inspect the named conflict. A suite installation needs internet.

| Check | Expected result | What it proves |
|---|---|---|
| test | 57 passed for this release | The add-on and earlier dashboard checks work with controlled inputs. |
| evaluate | 17 of 17 guards, 2 worked examples | Checks known failure modes. No claim about real-world accuracy. |
| accept | 7 checks on laptop files | Both markets screen, replay and retrieve. The Infosys ratio matches 2.31. |
| verify | Changed or missing 0 | Original files covered by the baseline still match. Added files are counted separately. |

If a row says CHECK, the command returns a failure code and records a JSON result. A missing index or no cached embedding model requires the original retrieval setup. Run the existing RAG CLI without --llm once to populate the cache, after backing up. The offline worker requests cached Hugging Face weights. An abstaining saved report can legitimately fail the positive disclosure test. Keep the abstention case and use a supported FY2024 question to prepare positive examples.

### Build a real evaluation set

Use your own annotated cases. Compare the saved question and claims to the actual filing before assigning expected labels. Reusing the top search result as the correct answer biases the test. Use separate companies, passages and questions for independent testing when you expand scope.

```powershell
$r = Get-Content .\outputs\india_rag.json -Raw -Encoding UTF8 | ConvertFrom-Json
$r.question
$r.answer.result.claims
$r.evidence | Select-Object id,location
```

For the exact revenue question previously shown, pages 37 and 38 supplied passages india-0166 and india-0177. Verify these IDs still match your current index. If your saved answer contains one claim and you personally verified its meaning, the command below is an example of recording one positive label. Use no for a contradicted or unsupported claim. Give one yes/no per claim in order, or omit --support to leave the answer ungraded.

```powershell
python -m risk_suite capture --market india --id revenue-01 --expected answer --gold india-0166 india-0177 --support yes
python -m risk_suite evaluate --cases .\outputs\risk_suite\cases.jsonl
```

Confirm with YES only when the displayed question is correct. Each case ID must be unique. For a saved unsupported-year question, use `python -m risk_suite capture --market india --id future-01 --expected abstain` while that file is current. Capture and back up each report before generating a different one. Add US cases in the same way with --market us. The Evaluation tab displays the two built-in examples. The custom score is in the new eval file printed by the command.

- **Recall@5** measures the fraction of known relevant passages found in the first five. **MRR@5** rewards putting the first relevant passage higher. Only cases with relevant IDs count toward retrieval scores.
- **Citation match** checks whether a cited quote really occurs in the indicated passage. The guard checks issuer, year, domain, passage IDs and a 15–240 character quote. Human labels measure whether each claim follows from its evidence. A null rate means there are no labels or no eligible cases.
- **Abstention** measures withholding an answer on questions marked unanswerable. A provider failure is separate. The answerable review rate measures reaching review, which does not establish correctness.
- **Classifier metrics** are recalculated from saved predictions, when present. Macro-F1 gives each category equal weight. A false alert means a neutral example was classified as a specific risk.

## 4. Connect Gemini and M7 without exposing a key

Check the same terminal in which you will start the service. Never paste a key into this chat, source code, test fixtures or Git.

```powershell
[bool]$env:GEMINI_API_KEY
```

If False, use this block. Paste only the API key when prompted. The prompt hides the characters. This sets the key only for the current shell and its child processes.

```powershell
$secret = Read-Host "Gemini API key" -AsSecureString
$env:GEMINI_API_KEY = ([System.Net.NetworkCredential]::new("", $secret)).Password.Trim()
Remove-Variable secret
[bool]$env:GEMINI_API_KEY
```

```powershell
python -m scripts.review_agent --market india --ask-gemini "Show the FY2024 current ratio"
```

**Checkpoint** — Gemini selects current_ratio, Python returns 2.31. True means a variable exists. HTTP 400 can indicate a rejected request, invalid key or schema mismatch. Read the sanitized diagnostic from the original CLI. Compare a direct --task current_ratio run. A successful direct route only proves the data and explicit tool. A missing key, quota limit or unavailable model still requires resolution for the online route. Keep the same terminal open and restart the server if you set the key after launching it.

## 5. Verify the trained model before using it

The first Colab screenshot warned about PEFT being applied twice. Use the clean M6B run before claiming those scores. If you already have the verified export, start with the metadata check. Otherwise use the recovery notebook 06b_verify_disclosure.ipynb in a fresh Colab GPU session. Execute once from top to bottom. Leave the optional report upload off for the first run, complete the export and extract it into a new folder models/disclosure_v1_verified. Keep experiment.json, verification.json, test_predictions.json, risk_passages_v1.jsonl, adapter and tokenizer directly inside it. Keep older exports separate.

```powershell
python -m scripts.review_agent --check-export
$cpuFolder = Join-Path $env:LOCALAPPDATA "FinancialRiskClassifierVenv"
$cpuPython = Join-Path $cpuFolder "Scripts\python.exe"
Test-Path $cpuPython
```

If False, create this separate CPU environment once. Use an installed compatible interpreter. If a wheel is unavailable for 3.14, use a fresh 3.12 environment and set RISK_CPU_PYTHON to its full python.exe path.

```powershell
py -3.14 -m venv "$cpuFolder"
& $cpuPython -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
& $cpuPython -m pip install -r requirements-workflow.txt -r requirements-classifier.txt
& $cpuPython -m pip check
```

The first download can require about 1 GB for the base model plus several GB for libraries and cache. Run these from the project root after checking the export.

```powershell
& $cpuPython -m scripts.review_agent --check-cpu --allow-download
& $cpuPython -m scripts.review_agent --market us --task disclosures --local
python -m risk_suite evaluate
python -m risk_suite accept --gemini --local
```

**Checkpoint** — 25/25 replay means the CPU produced the same labels as Colab. Accuracy measures agreement with the annotated test set. A long passage may be marked too_long and sent for manual review. Do not silently truncate it. The full acceptance run checks **14 paths** including both companies, the FY2035 refusal, the Gemini planner, adapter verification, CPU replay and suggestions. It can send up to four requests to Gemini including public excerpts. Check all rows. A disagreement or unavailable model remains an open item.

## 6. Run the API and both interfaces

**Terminal A** · Keep it open in the project root. This enables project tools. The Gemini flag permits online operations only when also selected explicitly in the browser.

```powershell
python -m risk_suite serve --tools --gemini
```

Open [the dashboard](http://127.0.0.1:8787). A plain `serve` runs only the saved-review service. `serve --tools` enables project tools without Gemini. Stop the server with Ctrl+C before changing modes.

**Terminal B** · Open another VS Code terminal, return to the same project root and activate .venv as in step 1.

```powershell
python -m risk_suite smoke
Invoke-RestMethod http://127.0.0.1:8787/ready
Invoke-RestMethod http://127.0.0.1:8787/api/operations
python -m risk_suite streamlit
```

Open [Streamlit](http://127.0.0.1:8501) and [API documentation](http://127.0.0.1:8787/docs). The seven smoke requests should each return 200. The API documentation page may require internet for its interface assets. The built-in dashboard is self-contained.

1. In the report menu choose **Infosys · My report**. The first view defaults to a worked example. Check your five numbers and anomaly status. An unavailable model must stay unassessed.
2. Choose **Evidence review**, inspect page 38 against the claim and quote, then record a decision with a reason. Open **Review log**, refresh the page and check the saved note. Download the JSON. An abstention or failed citation cannot be approved.
3. In **Project tools**, select the company again. Run Current ratio. Then use Search the local filings, Ask Gemini with evidence, Let Gemini choose a tool, and Classify saved disclosures. Review the route, source passages and any draft labels. A live tool result is separate from the selected saved report. You can reopen the latest five jobs per market, download a run and review eligible outputs.
4. Open **Evaluation** and **Operations**. Compare API readiness with process health. The Streamlit app shares report decisions. Refresh it to fetch new records.
5. Stop both terminals with Ctrl+C when switching services. Later remove the session key using `Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue`.

## 7. Finish PostgreSQL, Docker, CI/CD and monitoring

Open **risk_suite/docs/DEPLOY.md** in VS Code. It includes the database connection, containers, private release, rollback, alerts and Git commands. It also describes which processes can access the project models. Complete those checks separately from the local browser test.

## 8. Final handoff

```powershell
python -m risk_suite verify
python -m pytest -q
python -m risk_suite test
git diff --stat
git status --short
```

Keep the evaluation and acceptance JSONs, test counts, private deployment health response and a screenshot of a reviewed report. Never upload the private backup or tokens. Check the deployment guide before staging. If a checkpoint fails, record the exact command and sanitized message. Only describe passing functionality in your CV.

**Interview explanation** — “The platform screens five financial metrics for two FY2024 filings. A constrained agent can choose a tool, and the tool looks up the calculated value. For a disclosure question, I retrieve relevant passages and check each quoted source before a person reviews the claim. I track retrieval, correct abstention and unsupported claims separately. The classifier adds review suggestions. It cannot establish financial distress by itself.”
