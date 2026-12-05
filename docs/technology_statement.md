# Technology Statement — IBM Bob & Ops ECHO

## Architecture
- **Language & Interface:** Python 3.10+ with a multipage Streamlit web interface (`app.py` via `st.navigation`) featuring three pages: `pages/1_Dashboard.py` (Overview Dashboard), `pages/2_Maintenance.py` (Ticket Analysis), and `pages/3_History.py` (Case & Decision History with CSV export), alongside a CLI entry point (`main.py`).
- **Design System & Services:** Dual-theme support (`Dark Industrial` and `Light Enterprise`) using CSS variables in `ui/theme.py` and shared components in `ui/components.py`, with real-data aggregation from `data/*.csv` and `decisions_log.jsonl` separated into `services/dashboard.py`.
- **Coordination Pattern:** An Orchestrator runs three specialist agents (`Intake`, `Memory`, and `Risk Context`) followed by a critic (`Red Team`) before presenting the report for human decision.
- **Tools:** Six JSON-Schema-ready functions: fault history search, SOP search, contract & supplier lookup, risk assessment, asset lookup, and decision logging.
- **Retrieval:** Word-overlap matching (Jaccard similarity) over CSV files with source attribution on every result.
- **Guardrails:** Deterministic rules that reject adversarial/policy-bypass and out-of-scope requests prior to any retrieval.
- **Evidence Confidence:** Six evidence items, a declared `0.67` threshold, and an explicit escalation rule.
- **Testing:** Core acceptance and unit tests in `tests/`, dashboard service unit tests (`tests/test_dashboard_service.py`), and a 10-case golden evaluation set (`eval/run_eval.py`).
- **IBM watsonx.ai:** Disabled in the current version; an optional integration layer is ready in `echo/llm.py`, and the system falls back automatically to deterministic rules.
- **watsonx Orchestrate:** Not used in this version; orchestration and tool calling are implemented directly in Python.

## How We Used IBM Bob
IBM Bob was used to review and develop the project across its three modes:
- **Ask Mode:** To review the code in `echo/` and `tests/`, identify gaps in retrieval, source attribution, and severity ordering, and recommend improvements to the architecture diagram in `docs/architecture.md`.
- **Plan Mode:** To plan the interactive user interface (`app.py`), section layout, and the ordering of warnings and cited sources prior to implementation.
- **Agent Mode:** To implement the initial Streamlit interface (`app.py` and `requirements.txt`), update `docs/architecture.md`, and run unit tests to verify core logic integrity.
- **Configuration & Documentation:** `AGENTS.md` and `.bobignore` were used to enforce workspace rules and protect secrets, and actual session reports were exported to `bob_sessions/`.

## Built Inside vs. Outside Bob
- **Outside Bob:** Initial project structure, synthetic demo datasets (`data/`), core agents (`echo/`), evaluation/acceptance tests (`eval/` and `tests/`), and the Dashboard v1.1 multipage UI upgrade (`pages/`, `ui/`, `services/dashboard.py`).
- **Inside Bob:** Code review, planning and building the initial `app.py` and `requirements.txt`, and updating the architecture diagram and documentation in `docs/architecture.md`.

## Declared Technical Limitations
Red Team rules are deterministic rather than LLM-based, the dataset is small and synthetic, the golden evaluation set was authored internally, and measured pipeline latency does not include external LLM calls.