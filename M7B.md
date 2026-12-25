# Financial Risk Intelligence Platform
## M7B · Select a tool, inspect the evidence, and run a local adapter

Start with the three offline examples. You can do these while the verified Colab export is pending. The default route reads existing reports and writes a new JSON result. No existing project file needs replacing.

### 1. Install the new files manually

Open the project in VS Code and extract the ZIP to a temporary folder. Copy the files inside each folder to the same folder in your project. Keep both files named review_agent.py in their own directories.

| File | Purpose |
|---|---|
| src/review_agent.py | Defines the graph, allowed tasks and model-assisted routing |
| src/disclosure_tool.py | Checks the M6B experiment and runs the optional local adapter |
| scripts/review_agent.py | Reads your choices and saves a timestamped result |
| tests/test_review_agent.py | Checks the new behaviour using local fixtures |
| requirements-classifier.txt | Optional packages for local inference |
| M7B.md | This lesson |

Prerequisite for the graph is the M7A version of src/financial_workflow.py with the replay node, plus requirements-workflow.txt installed. Use your existing PowerShell window in the project root with the original virtual environment active. If you missed the prior package, copy the M7A files from that package first. Only if LangGraph is missing, run python -m pip install -r requirements-workflow.txt.

Run one command at a time.

```powershell
python -m pytest -q tests/test_financial_workflow.py tests/test_review_agent.py
python -m pytest -q
```

The first command covers 20 previous workflow tests and 34 new tests. The second covers everything installed in your project. Tests simulate external services. They cannot verify your Gemini credentials or the contents of your adapter.

### 2. Read a known metric

```powershell
python -m scripts.review_agent --market india --task revenue_growth
```

Follow plan → snapshot → metric → finish. The plan names an operation. Snapshot invokes your existing M7A graph to validate the company and read the report. The metric tool checks the status and numerical value. The result includes the source reference, tool and trace. Your original Infosys FY2024 report should return 4.7 for Revenue Growth (%). An analyzed zero is valid. Missing, invalid or non-finite numbers produce unavailable.

Repeat with profit_margin, debt_ratio, current_ratio or cash_flow_growth. Use screen to see the rule flags and incomplete checks together. All values come from the existing report. A different input requires regenerating the report with your earlier pipeline.

### 3. Review a saved filing

```powershell
python -m scripts.review_agent --market india --task disclosures
python -m scripts.review_agent --market us --task disclosures
```

The India route reads outputs/infosys_analysis.json and outputs/india_rag.json. The US route reads outputs/apple_analysis.json and outputs/us_rag.json. The exercise supports the two M7A FY2024 examples. Use the saved question to interpret the evidence. This command does not run another document search.

A previous abstention, an empty evidence list or an explicit four-digit year outside 2024 leads to insufficient_evidence. This deliberately conservative year check can reject a comparison mentioning 2023. It is not a full date or intent parser. A wrong company, year, duplicate ID or missing source location stops the run. An available passage with valid metadata goes to needs_human_review. Check its actual meaning yourself.

Open the exact file printed after Saved in outputs/agent_reviews. Follow trace for M7B and workflow_trace for the inner M7A graph. Check reviews for each passage, source URL and location. The suggestion field is null until you use local inference. A saved answer is never reused as a fresh answer. A draft label cannot change the numeric screen.

### 4. Optional model-assisted tool selection

Use your original virtual environment with the Gemini setup from M5. This command sends the request text and fixed planning instructions to the existing external model. Use a public example. API quota or charges may apply. Skip this section to stay entirely offline.

```powershell
python -m scripts.review_agent --market india --ask-gemini "Show the FY2024 current ratio"
```

The expected tool is current_ratio. The figure in the original Infosys snapshot is 2.31. Inspect the chosen tool as well as the value. A model can pick a valid but inappropriate task. The workflow validates the task against a fixed list. An invalid response stops the run. Gemini cannot select a file path, enable an adapter, issue a command or rewrite the report. The market is set by the operator. This is a single tool choice, without an autonomous loop. The disclosures tool opens the existing saved review and never answers a new document question.

This integration expects src.llm_client.generate_structured(prompt, schema, validator) to return a dictionary with status generated_unverified and a result object on success. If your implementation differs, continue with --task and compare the function signature locally. Never paste a key into the source or share an environment file.

### 5. Optional M6B adapter checks

Extract only your own verified M6B ZIP to models/disclosure_v1_verified/. Keep experiment.json, verification.json, test_predictions.json, the original dataset, adapter/ and tokenizer/ directly inside this folder. Avoid additional nested directories. A path with spaces can be passed as --model-dir "path to the extracted folder".

```powershell
python -m scripts.review_agent --check-export
```

This inexpensive metadata check requires no PyTorch. It checks the recorded reload results, model, dataset fingerprint, class mapping, adapter configuration and required files. It cannot prove who created the folder or whether the model is correct. If verification.json is absent, run the new M6B notebook in a fresh session and export section 10. Keep the old run separate.

### 6. Optional CPU inference with a separate environment

Use this only after the export check passes. Create a separate environment outside the project to keep the original dependencies intact. These example commands assume 64-bit Windows, the Python launcher and Python 3.14. A Python 3.12 environment can also be used if already installed. The CPU library, model and cache require several GB of free disk space. The first base model download is approximately 1 GB. Local scoring also requires several GB of available RAM. Proceed one line at a time.

```powershell
$cpuFolder = Join-Path $env:LOCALAPPDATA "FinancialRiskClassifierVenv"
py -3.14 -m venv "$cpuFolder"
$cpuPython = Join-Path $cpuFolder "Scripts\python.exe"
& $cpuPython -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
& $cpuPython -m pip install -r requirements-workflow.txt -r requirements-classifier.txt
& $cpuPython -m pip check
& $cpuPython -m scripts.review_agent --check-cpu --allow-download
```

The final line permits downloading the exact base revision listed by your M6B export from Hugging Face. The local classifier reads the tokenizer and LoRA weights from your disk. It scores the five letter tokens using the original prompt. It compares CPU labels to all 25 saved Colab predictions before using the model on a new passage. A match counts identical errors too. CPU float32 and Colab mixed precision may differ. If labels differ, the tool stops. Keep using the manual route and examine the listed IDs. Never edit expected labels to make the test pass.

After a match, run the local disclosure task. You can omit --allow-download with the weights cached. Recreate the two PowerShell path variables if you reopen the terminal.

```powershell
& $cpuPython -m scripts.review_agent --market us --task disclosures --local
```

The 25-case check repeats before each classification run. Expect a longer wait on CPU. For a long input above 768 tokens including the prompt, the model_status field shows too_long and the entry remains available to the analyst. Avoid truncating evidence without reviewing its meaning. If you only see insufficient_evidence, the workflow intentionally skipped all model calls. Use the original environment for the Gemini option and full project tests.

### 7. Inspect one case like an analyst

1. Read one passage and record your own label before looking at the suggestion.
2. Identify the exact words supporting your label. A risk-management policy alone is insufficient evidence of distress.
3. Read the suggested label. What changed your mind, if anything?
4. Check that the five numeric rules retain their original values. The classifier can make false alerts. It should never decide that a company is financially unsafe.

The review output is a draft. A separate reviewer decision log and independent evaluation dataset are future exercises. This package has no trading, posting or external notification actions.
