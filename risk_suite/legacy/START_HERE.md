# Financial Risk Intelligence Platform
## Tonight's demo • FY2024 analyst workbench

This local app ties together saved reports, a citation check and human review. It works with the two examples inside the ZIP even before you connect your own files. It never reads your API key, starts a training job or contacts Gemini. It needs internet for the initial package install. Opening a source link goes to the filing website.

### 1. Start on Windows

1. Extract the ZIP into a temporary folder. Copy only the **risk_demo** folder into your project next to main.py and outputs. Keep all existing folders in place. You should see risk_demo/start_demo.cmd inside the project.
2. Open risk_demo in Windows Explorer and double-click start_demo.cmd. It uses the Python 3.14 launcher and creates an isolated environment under your local application data folder. Leave that window open. The first launch installs FastAPI and Uvicorn.
3. Open http://127.0.0.1:8765 in your browser. Stop the server later with Ctrl+C. Only one copy should run at a time. The original .venv is unchanged.
4. If a Windows policy prevents launching the batch file, use the project root in PowerShell. Read any installation errors before continuing.

```powershell
$envPath = Join-Path $env:LOCALAPPDATA "FinancialRiskDemo314"
py -3.14 -m venv "$envPath"
$demo = Join-Path $envPath "Scripts\python.exe"
& $demo -m pip install -r risk_demo/requirements.txt
& $demo -m risk_demo
```

### 2. Give a two-minute demonstration

- **Overview.** Open the Infosys revenue example. The analysis snapshot reports 4.7% growth and a current ratio of 2.31. Compare the two years. Explain why five unflagged checks cannot establish financial safety.
- **Evidence review.** Inspect the revenue claim and expand the page 38 source passage. Check the categories and whether the software services amount is larger. Read the table columns in the original PDF if unsure. Choose a verdict and write your reasoning. Save it, refresh and confirm the review is still in the log.
- **Failure case.** Switch to the FY2035 example. The source only covers FY2024 and the saved response abstained. Check that the financial overview remains available and approval is disabled.
- **Your project.** Select a My report option if available. Export JSON for your own review. The export includes excerpts and review notes, so inspect the content before sharing.

### 3. Connect your own data

The app finds these filenames relative to the parent of risk_demo. Refresh the browser after adding or updating them.

| Company | Required snapshot | Optional saved evidence |
|---|---|---|
| Infosys Limited | outputs/infosys_analysis.json | outputs/india_rag.json |
| Apple Inc. | outputs/apple_analysis.json | outputs/us_rag.json |

The app uses the original FY2024 issuer and filing identifiers from M7A. It checks market, issuer, year, unique passage IDs, expected source domains, location and quoted text. A report can have no evidence. A missing metric stays incomplete. For another filing or issuer, extend the mapping and add tests first. Domain validation does not verify the source document. A claimed fact can be false even when the exact quotation appears. The year check is conservative and blocks answered comparisons naming another four-digit year.

The two **worked examples** were reconstructed from the Infosys JSON and previous terminal results provided in this project. They contain two shortened revenue passages and an illustrative empty evidence list for the prior FY2035 abstention. They are saved examples, not fresh model output. The application reads existing metrics and flags. It does not recompute or independently audit the accounting, run the retriever, call LangGraph, or classify new passages. Use your original project environment and commands for live demonstrations of those components. The local document review is deliberately independent of model availability.

Review history is stored in outputs/workbench/reviews.sqlite3, keyed to the displayed snapshot. The log shows the 20 latest entries for that version. Use only public examples. Keep the database and any real outputs outside Git. There is no multi-user authentication.

### 4. Exercise the checks

From the project root in another PowerShell terminal after the first launch, run the following.

```powershell
$demo = Join-Path $env:LOCALAPPDATA "FinancialRiskDemo314\Scripts\python.exe"
& $demo -m risk_demo.evaluate
& $demo -m pip install -r risk_demo/requirements-test.txt
& $demo -m pytest -q risk_demo/tests/workbench_checks.py
```

The first command saves a timestamped evaluation under outputs/workbench. The last command checks the API and database too. The 26 tests include the 17 evaluation scenarios. Do not add the two counts or treat the pass percentage as model accuracy. The cases include an invented quote and a false claim paired with a valid quotation. The latter is expected to require human review. This demonstrates the limits of exact matching.

For a demo of the backend open http://127.0.0.1:8765/health or http://127.0.0.1:8765/api/reports/revenue. The read time is a local measurement for that request, not a model latency benchmark.

### 5. Optional packaging after the demonstration

The Dockerfile is for samples only. From the project root use the risk_demo folder as the build context. No secrets or original project reports belong in this image.

```powershell
docker build -t financial-workbench risk_demo
docker run --rm -p 127.0.0.1:8765:8765 -v workbench-history:/app/outputs financial-workbench
```

To enable the optional CI example in your own repository, review workbench-ci.yml.example and copy it to .github/workflows/workbench-ci.yml. These are starter files. Verify Docker and GitHub Actions separately before claiming deployment.

### What to finish after the demo

Collect independently labelled retrieval questions and unsupported cases. Measure retrieval quality and claim support separately. Integrate live inference, verify the M6B adapter, and check differences in numeric precision. For a hosted version plan authentication, access control, database migrations, secret management, monitoring and deployment verification before opening access.
