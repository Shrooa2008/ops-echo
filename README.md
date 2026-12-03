# Ops ECHO — MVP (Data Demo)

An AI-powered maintenance decision support agent. It retrieves past incidents, links them to contract, supplier, and spare part data, stress-tests the recommendation through Red Team, then presents a fully cited report with explicit limitations and leaves the final decision to the human.

> **All data is synthetic (Data Demo).** No connection to live production systems, Maximo, sensors, or equipment control.

## The Problem

A maintenance ticket alone is insufficient for a sound decision. The asset's fault history, previous actions and their outcomes, the active contract, the supplier, and spare part availability are scattered across multiple sources. Ops ECHO consolidates them into a single verifiable report.

## Quick Start

**Requirement:** Python 3.10 or later.

```bash
# CLI demo — P-101 seal leak scenario
python main.py

# Custom ticket
python main.py "Vibration on compressor C-201"

# Unit tests
python -m unittest -v

# Golden-set evaluation (10 cases)
python eval/run_eval.py
```

## Streamlit Interface

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open the URL shown in the terminal (typically `http://localhost:8501`).

## Workflow

```text
Ticket → Intake → Memory (past cases + SOP) → Risk Context (contract, supplier, spare parts)
       → Red Team → Evidence Confidence & Escalation Decision → Report → Human Decision → Log
```

| Component | Role |
|---|---|
| Orchestrator (Supervisor) | Coordinates agent execution order and assembles the final report |
| Intake | Extracts asset ID and symptom; requests missing fields; applies policy and scope guards |
| Memory | Retrieves past incidents and SOPs with their sources |
| Risk Context | Links contract, supplier, and spare part data; assesses risk using interpretable rules |
| Red Team | Stress-tests the initial recommendation; raises objections with cited sources or flags them for verification |

## What the System Presents

- Affected asset and its criticality.
- Past similar incidents with sources; caution flag when outcome is unknown.
- Risk level (Low / Medium / High) with contributing factors.
- Initial recommendation and Red Team objections.
- **Evidence confidence** (number of available evidence items out of 6; threshold 0.67).
- **Escalation decision** with named recipients (Reliability Engineer or HSE Safety Officer).
- Human decision options: Accept, Modify, Reject, Request Info.

## Behaviour in Edge Cases

| Scenario | Behaviour |
|---|---|
| Asset with no fault history | Declares no records found; never invents history |
| Contract or supplier data unavailable | Declares data unavailable; never infers an expiry date |
| Incomplete or ambiguous ticket | Requests missing fields before producing any result |
| Out-of-scope request | Refuses and performs no retrieval |
| Attempted safety-rule bypass or data extraction | Blocks and refers to a human administrator |

## Project Structure

| Path | Purpose |
|---|---|
| `app.py` | Interactive web interface (Streamlit) |
| `main.py` | Command-line entry point |
| `requirements.txt` | Interface dependencies |
| `echo/` | Agents, tools, guards, orchestrator, and confidence scoring |
| `data/` | Synthetic demo data with consistent identifiers |
| `eval/` | Golden test set and evaluation script |
| `tests/` | Acceptance-criteria unit tests |
| `docs/` | Architecture, MVP flow, data reference, evaluation results |
| `bob_sessions/` | IBM Bob session reports |
| `AGENTS.md` | Project instructions for IBM Bob |

## Evaluation

Golden-set results are in [`docs/eval_results.md`](docs/eval_results.md). Success criteria:

| Criterion | Target |
|---|---|
| Answer correctness | 8 of 10 |
| Source citation | Every answer cites a source |
| Correct escalation | 9 of 10 |
| Full pipeline latency | Under 2 minutes |

> The golden set was written by the same team on synthetic data, so it is an internal test rather than an independent evaluation. No improvement in speed or accuracy on real data has been measured.

## Version 1 Limitations

- Retrieval uses simple word-overlap similarity (Jaccard), not embeddings.
- Red Team is rule-based, not a language model.
- Data is synthetic and small.
- No integration with Maximo or live systems; no sensors; no work-order or purchase-order execution.

## Notes

- **Reference date** for demo data is fixed (`2026-11-28`) for reproducibility. Override with environment variable `ECHO_TODAY=YYYY-MM-DD`.
- **watsonx.ai is optional.** Activate by setting environment variables `WATSONX_APIKEY`, `WATSONX_URL`, and `WATSONX_PROJECT_ID` and installing `ibm-watsonx-ai`. Without them, the system runs on rules only.
- Never commit API keys or real credentials to the repository.

## Documentation

- [Architecture Overview](docs/architecture.md)
- [MVP Flow & Success Criteria](docs/mvp_flow.md)
- [Problem & Solution Statement](docs/problem_solution_statement.md)
- [Technology Statement](docs/technology_statement.md)
