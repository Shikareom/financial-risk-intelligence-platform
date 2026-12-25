# Financial Risk Intelligence Platform
## M6B and M7A • Verify training and run an offline analyst review

**Goal**  
Reproduce the training experiment safely and use a graph to review an existing financial screen with optional saved evidence. You can complete the graph exercise even when Colab has no GPU available.

### 1. Keep the manual setup simple

Extract this package to a temporary folder in Windows. In VS Code Explorer, copy the following individual files into their matching folders in the project. Leave existing code in place. If the same filename already exists from an earlier lesson, keep a backup and compare the two versions before using this revision. Do not replace an entire folder.

| File | What you learn |
|---|---|
| `notebooks/06b_verify_disclosure.ipynb` | Train once, reload the adapter and compare predictions |
| `src/financial_workflow.py` | Define graph state, nodes, conditional routes and evidence checks |
| `scripts/run_workflow.py` | Run the graph, read its trace and save a new result |
| `tests/test_financial_workflow.py` | Exercise 20 cases, including wrong-company data and stale evidence |
| `requirements-workflow.txt` | Install LangGraph separately from the original requirements |

Keep the original M6 notebook. The new one is self-contained. The existing main.py and the original 46 project tests stay in place.

### 2. M6B in Google Colab

1. If your first session is still active, save its ZIP using section 10 of the original notebook. Keep this provisional experiment separate.
2. Upload the new notebook. Choose an available GPU and restart the session first if it has already loaded a model. Run the cells once in order, keeping MODE set to lora. Your original dataset is embedded. Skip section 9 by leaving the switch off for the simplest run.
3. In section 6, investigate any repeated PEFT attachment warning. If the guard stops training, restart from section 1 in a new session. Do not repeatedly train the same in-memory model. If the runtime asks for a restart after package installation, restart and rerun from section 1.
4. Section 7 reloads a fresh copy of the exact base revision used in this session. It compares a new base and a disabled adapter against the original validation predictions, reloads the adapter from disk and compares labels on the 20 validation and 25 test examples.
5. Look for `RELOAD PASS | validation 20/20 | test 25/25`. This means predictions agree after saving. Identical mistakes also match. Use the results table to measure accuracy, macro-F1 and false alerts.
6. Section 9 can optionally create a review queue for **one** saved public report. To try this, choose the same report you will replay later, for example outputs/us_rag.json. Check first that its question and nonempty evidence are appropriate. Only upload a public report. The 768-token limit covers the full prompt. If the optional step encounters a longer passage, leave this step off and continue to section 10. Do not silently truncate source text.
7. Section 10 downloads a ZIP. If necessary, download the risk_run ZIP manually in Colab's Files panel. Extract it into a new directory such as models/disclosure_v1_verified. Keep metrics.json, verification.json and the adapter folder at that level. Preserve older versions separately.

**How to evaluate**  
The earlier provisional test results were 0.786 macro-F1 and 3 false alerts on 5 neutral examples. The clean run can differ. Keep the new results even when the old values were higher. With 25 synthetic examples, one error moves accuracy by four percentage points. The next evaluation after changing training examples or thresholds should use a newly labelled holdout from different issuers. A review label alone cannot establish a financial problem.

### 3. M7A in VS Code

Use the PowerShell terminal in the project root with the existing virtual environment active. Run each command separately. If dependency installation or pip check reports a conflict, review it before proceeding. Avoid force-upgrading the rest of the project.

```powershell
python -m pip install -r requirements-workflow.txt
python -m pip check
python -m pytest -q tests/test_financial_workflow.py
python -m pytest -q
```

The new file contains 20 tests. The full count depends on what is already in your project. The tests use synthetic reports, run the real graph and substitute test functions for live services.

### 4. Trace the graph offline

A node is a Python function that performs one step. The state is the dictionary of results passed along the graph. A conditional edge chooses the next node. These routes use explicit rules. The model cannot autonomously select tools or change the five financial findings.

Run these separately. Both examples work with saved reports. You can use the existing virtual environment without Gemini credentials.

```powershell
python -m scripts.run_workflow --market india
python -m scripts.run_workflow --market india --saved-rag
```

| Input | Expected trace and outcome |
|---|---|
| Existing FY2024 Infosys analysis | load_report → screen → finish. Expect screen_only. |
| Same analysis with saved evidence | load_report → screen → replay → finish. Expect saved_evidence_only when passages exist and the previous report did not abstain. |
| Saved result was insufficient_evidence or the evidence list is empty | The replay ends with insufficient_evidence. No draft labels are attached. |
| Mismatched issuer, year, market or duplicate passage | The graph stops and reports the problem. Check the original report. |

For India, the graph reads outputs/infosys_analysis.json and optionally outputs/india_rag.json. For the US, it reads outputs/apple_analysis.json and optionally outputs/us_rag.json. The two examples are restricted to the specified FY2024 reports. A replay retains the saved question and checks the metadata. It does not independently establish whether the passages answer the question or copy prior generated claims into a new answer.

Open the exact JSON file printed after Saved in outputs/workflows. Every run writes a separate report. Compare flags, missing, evidence, suggestions, status and trace. An empty flags list means that none of the configured rules returned review. Missing checks remain separate. Neither observation certifies financial safety.

### 5. Optional connection to the classifier

Only use the next command if section 9 produced a review_queue.json from the same US report and you extracted the verified ZIP as described above. For an Indian queue change the market to india. This route consumes saved predictions. It does not load Qwen on your laptop.

```powershell
python -m scripts.run_workflow --market us --saved-rag --review-queue ".\models\disclosure_v1_verified\review_queue.json"
```

A draft must match the exact chunk ID, issuer, year, source, location and text. Zero matches can mean the report changed, an abstention was retained or the review file belongs to another run. Each matched suggestion stays under needs_human_review. Check the cited text before using it.

### 6. Optional live routes for a later lesson

The default exercise uses no live retrieval or generation. The optional --question path expects src.retriever.retrieve(market, question, top_k=5). The optional --llm path also expects src.llm_client.generate_structured, src.rag_engine.RAG_SCHEMA and src.rag_engine.validate_rag_answer. Confirm those functions match your local code before using live routes. The --llm option sends the selected evidence to the configured provider. Use public material only. The saved replay rejects a new question or --llm.

**Interview exercise**  
Describe the difference between a repeatable adapter, a classifier that predicts the correct risk, and a claim supported by a document. Each requires a separate check. Identify which check catches a stale passage, why the FY2035 answer should remain unsupported, and why an analyst must still review the suggested category.
