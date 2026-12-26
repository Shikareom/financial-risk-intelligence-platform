# Financial Risk Intelligence Platform

<!-- review-overview -->
[![CI](https://github.com/Shikareom/financial-risk-intelligence-platform/actions/workflows/financial-risk-ci.yml/badge.svg?branch=main)](https://github.com/Shikareom/financial-risk-intelligence-platform/actions/workflows/financial-risk-ci.yml)

[Run the demo](#a-five-minute-walkthrough) · [Architecture](#architecture) · [Results](#what-was-measured) · [Training](notebooks/06_disclosure_classifier.ipynb) · [Deployment](risk_suite/docs/DEPLOY.md)

An analyst can compare two years of financial data, inspect a warning, and check the source passage behind an AI-generated claim. The examples use Apple’s US FY2024 Form 10-K and Infosys’s FY2024 consolidated Ind AS statements.

## A five-minute walkthrough

In a fresh checkout, run these commands from the repository root with Python and pip available. The setup command creates a separate environment for the review interface and installs its dependencies. The built-in examples use SQLite and require no Gemini key.

```powershell
python -m risk_suite setup
python -m risk_suite test
python -m risk_suite evaluate
python -m risk_suite serve
```

Open [the analyst workspace](http://127.0.0.1:8787). Select the revenue example and inspect its evidence. Compare it with the future-year example where the source cannot establish an actual result. The evaluation command writes a local JSON report under `outputs/risk_suite/`. Full company reports, local model weights and live tools require separate setup.

## How an analyst uses it

| Question | System behavior | Analyst check |
|---|---|---|
| Can the company cover current obligations? | Python divides current assets by current liabilities. Infosys FY2024 has ₹89,432 crore ÷ ₹38,794 crore ≈ 2.31×. | Check the reporting period, units and liquidity of the assets. |
| What generates revenue? | The retrieval pipeline ranks filing passages. Gemini can propose claims with a chunk ID and quotation. | Read the cited text in context. A matching quotation alone cannot prove the interpretation. |
| What was actual revenue in FY2035? | A question outside the filing’s evidence should trigger abstention. | Confirm no figure was invented. |
| Which disclosures deserve review? | A fine-tuned classifier suggests a risk category or insufficient evidence. | Review false alerts, especially passages that mention a risk without reporting a problem. |

The five screening metrics cover revenue growth, net profit margin, debt to assets, current ratio and operating cash flow growth. Missing inputs can leave a metric unavailable. Anomaly assessment is withheld when a validated reference model is absent. Screening flags support investigation and do not predict bankruptcy.

## Architecture

```mermaid
flowchart TD
    F["SEC and Ind AS filings"] --> M["Five financial metrics and risk rules"]
    F --> R["Hybrid passage retrieval"]
    M --> W["LangGraph review workflow"]
    R --> W
    W --> G["Gemini claims and citation checks"]
    W --> L["Qwen LoRA disclosure suggestions"]
    M --> A["FastAPI review service"]
    G --> A
    L --> A
    A <-->|Reports and decisions| U["Dashboard or Streamlit"]
    A --> D["SQLite or PostgreSQL"]
    P["Prometheus"] -->|Scrapes metrics| A
```


- **Financial analysis** — Python adapters read US and Indian financial inputs. Deterministic rules compute the numbers and preserve unavailable states.
- **Review workflow** — LangGraph routes approved tasks. The evidence review separates a generated claim, its source and the analyst’s judgment.
- **Interfaces and persistence** — FastAPI serves the dashboard. Streamlit offers a second interface. Local review can use SQLite. The two-service setup shares PostgreSQL events.
- **Operations** — Docker Compose runs the review API and database. A separate exporter exposes tool times and outcomes to Prometheus. See [live monitoring](risk_watch/README.md).

## What was measured

One recorded experiment used 120 synthetic passages across five labels and a held-out set of 25. The following numbers come from saved predictions. Re-running the suite without the model artifacts does not reproduce training.

| Classifier | Correct | Accuracy | Macro-F1 | False alerts on 5 neutral passages |
|---|---:|---:|---:|---:|
| TF-IDF baseline | 14/25 | 56% | 0.544 | 4 |
| Untuned Qwen | 5/25 | 20% | 0.069 | 5 |
| Qwen2.5-0.5B-Instruct with LoRA | 22/25 | 88% | 0.877 | 2 |

The tuned model correctly classified eight more examples than TF-IDF. Two of five neutral examples still triggered alerts. A single prediction changes accuracy by four percentage points. Real filing performance requires a larger independently labelled evaluation.

A separate run passed 17 of 17 guard checks. The built-in retrieval evaluation covered one answerable question and one abstention. The unsupported-claim rate remains unmeasured because that run had no human-labelled claims.

## Deployment checks

The full local setup runs the AI tools. The private Codespaces deployment serves saved reports with live tools disabled. Keep forwarded ports private because the review service has no user authentication.

| Check | Observed result |
|---|---|
| GitHub Actions | 118/118 Windows core tests passed on Python 3.14. PostgreSQL and Docker checks passed before publication to GHCR. |
| Cloud review | 7/7 checks passed across financial metrics, citations, saved reviews, abstention, history isolation, guards and tool settings. |
| Outage drill | Prometheus fired `RiskServiceDown`. The test script restarted the API and the alert cleared. |
| Recovery | An isolated PostgreSQL restore reproduced the single saved review with all event fields matching. |

## Local deployment

| Component | Local address | Purpose |
|---|---|---|
| Windows API | `127.0.0.1:8787` | Executes enabled tools |
| Docker review API with local port override | `127.0.0.1:8788` | Reads shared results with tool execution disabled |
| PostgreSQL | `127.0.0.1:55432` | Stores events for both APIs |
| Prometheus | `127.0.0.1:9090` | Monitors the API and tool exporter |

The two APIs returned the same saved Infosys job ID in a local integration check. Tool time includes worker startup. HTTP request latency and full tool duration measure different work. Keep the analyst workspace on a trusted local network. Avoid publishing credentials, filings, unreviewed outputs or model exports.

<details>
<summary>Original project notes</summary>

# Financial Risk Intelligence Platform

An AI-powered financial research and risk intelligence platform designed to analyze corporate financial data,
identify potential financial risks and generate evidence-backed research reports.

## Current Features

- Revenue growth calculation
- Net profit margin calculation
- Debt-to-assets ratio calculation
- Current ratio calculation
- Operating cash flow growth calculation
- Financial input validation
- Exception handling
- Structured execution responses
- 21 passing automated unit tests

## Technology Stack

- Python
- pytest
- Git

## Run Locally

```bash
python main.py
```

## Run Tests

```bash
python -m pytest -v
```

## Project Status

Currently under development. The initial implementation
uses fictional financial data for testing.

</details>
