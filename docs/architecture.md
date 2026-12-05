# Ops ECHO — Architecture

## System Flow

```mermaid
flowchart TD
    UI["Streamlit Multipages\napp.py (st.navigation)\n1_Dashboard · 2_Maintenance · 3_History\nui/theme.py (Dark / Light)"]:::entry -->|"ticket_text"| ORC
    CLI["CLI  main.py\n──\nticket_text"]:::entry --> ORC
    UI <-->|"KPIs / Alerts / History"| SRV["services/dashboard.py\n(data/*.csv + decisions_log.jsonl)"]

    subgraph ORC["orchestrator.run_case()"]
        IA["① intake_agent\nregex: asset_id\nkeyword: symptom / fluid"]
        MA["② memory_agent\nJaccard similarity\ntop_k=3"]
        RC["③ risk_context_agent\nrule-based score\ninitial recommendation"]
        RT["④ red_team_agent\n6 checks\nadd objection / needs_verification"]

        IA -->|"status: needs_info\nmissing asset_id or symptom"| NI["⛔ report\nstatus: needs_info\nmissing_fields"]
        IA -->|"status: ok"| MA
        MA --> RC
        RC --> RT
        RT --> RPT["report\nstatus: ready_for_human_review"]
        RPT --> LLM["watsonx llm.generate()\noptional — rule-based fallback"]
        LLM --> FULL["report + llm_summary"]
    end

    subgraph TOOLS["echo/tools.py"]
        T1["get_asset()\nassets.csv"]
        T2["search_maintenance_history()\nmaintenance_history.csv"]
        T3["search_sops()\nsops.csv"]
        T4["get_contract_supplier()\ncontracts_suppliers.csv"]
        T5["assess_risk()\npoint-based rules"]
        T6["log_decision()\ndecisions_log.jsonl"]
    end

    IA --> T1
    MA --> T2
    MA --> T3
    RC --> T4
    RC --> T5
    FULL -->|"Supervisor decision\naccept/modify/reject/need_info"| T6

    NI --> HUMAN["🧑 Human Review"]
    FULL --> HUMAN

    classDef entry fill:#e0f0ff,stroke:#3b82d4
    classDef store fill:#f7f8fa,stroke:#e5e7eb
```

---

## Agents Table

| # | Agent | File | Inputs | Outputs | Tools Used |
|---|---|---|---|---|---|
| ① | `intake_agent` | \[suspicious link removed\] | `ticket_text` | `asset_id`, `symptom`, `fluid_known`, `missing`, `status` | `get_asset()` |
| ② | `memory_agent` | \[suspicious link removed\] | `asset_id`, `ticket_text` | `cases` with `similarity` + `outcome_known`, `sops`, `no_history` | `search_maintenance_history()`, `search_sops()` |
| ③ | `risk_context_agent` | \[suspicious link removed\] | `asset`, `cases`, `asset_id` | `risk_level`, `risk_factors`, `unknown_data`, `recommendation` | `get_contract_supplier()`, `assess_risk()` |
| ④ | `red_team_agent` | \[suspicious link removed\] | `intake`, `memory`, `risk` | `objections` list of two types: `objection` / `needs_verification` | — |

---

## Confidence & Evidence Evaluation Rules

### 1. Similarity Score (Jaccard)

Each record in `past_cases` carries a word-overlap Jaccard similarity score:

```
similarity = |tokens(query) ∩ tokens(text)| / |tokens(query) ∪ tokens(text)|
```

| Range | Interpretation |
|---|---|
| `0.00` | No shared tokens — record is automatically filtered out |
| `0.01 – 0.39` | Low similarity — highlighted in grey in the UI |
| `0.40+` | High similarity — highlighted in blue in the UI |

> **Warning:** Token matching operates on English vocabulary only. Purely Arabic tickets may return `similarity=0` and be filtered out even when relevant.

### 2. Outcome Reliability (`outcome_known`)

Each retrieved incident is classified as:

| Field | Value | Meaning |
|---|---|---|
| `outcome_known` | `True` | Documented outcome — treated as valid evidence |
| `outcome_known` | `False` | Outcome is `"Unknown"` in CSV — **cannot be treated as evidence of success** (flagged with ⚠️) |

### 3. Risk Scoring Rules (`assess_risk`)

| Condition | Points |
|---|---|
| `criticality == "High"` | +2 |
| Two or more prior incidents on the same asset | +2 |
| Contract expires within ≤ 60 days | +1 |
| Documented supplier delay history | +1 |
| Spare part `"out of stock"` | +2 |

**Final Risk Level:** `Low` if `< 3` points · `Medium` if `3–4` · `High` if `≥ 5`

### 4. Source Attribution

Every tool in `tools.py` attaches a `source` field to its output. Red Team objections explicitly cite their source, or state `"insufficient evidence"` when no reference exists.

---

## Reference Files

| File | Role |
|---|---|
| \[suspicious link removed\] | Main execution pipeline |
| \[suspicious link removed\] | Logic for the four specialist/critic agents |
| \[suspicious link removed\] | Tools + `TOOL_SCHEMAS` |
| \[suspicious link removed\] | Optional `watsonx.ai` integration |
| \[suspicious link removed\] | Multipage router (`st.navigation`), theme setup, and session state initialization |
| \[suspicious link removed\] | Overview Dashboard (KPIs, risk distribution, contract alerts, recent cases) |
| \[suspicious link removed\] | Maintenance ticket analysis interface (agents, Red Team, evidence, human decision) |
| \[suspicious link removed\] | Case & Decision History with search, filtering, CSV export, and report reopening |
| \[suspicious link removed\] | Dual theme system (`Dark Industrial` / `Light Enterprise`) via CSS variables |
| \[suspicious link removed\] | Shared UI components (KPI cards, non-truncating asset cards, pipeline bar) |
| \[suspicious link removed\] | Real-data aggregation from `data/*.csv`, `decisions_log.jsonl`, and session cases |
| \[suspicious link removed\] | CLI entry point |
