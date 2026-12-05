"""
services/dashboard.py - Real data aggregation and history helpers for Ops ECHO Dashboard & History.
Reads directly from data/*.csv, decisions_log.jsonl, and session-analyzed cases.
Never fabricates or hardcodes fake metrics.
"""
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
LOG_FILE = ROOT_DIR / "decisions_log.jsonl"


def _read_csv(filename: str) -> list[dict[str, str]]:
    path = DATA_DIR / filename
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_assets() -> list[dict[str, str]]:
    """Loads registered assets from data/assets.csv."""
    return _read_csv("assets.csv")


def load_maintenance_history() -> list[dict[str, str]]:
    """Loads historical maintenance incidents from data/maintenance_history.csv."""
    return _read_csv("maintenance_history.csv")


def load_contracts_suppliers() -> list[dict[str, str]]:
    """Loads contract and supplier records from data/contracts_suppliers.csv."""
    return _read_csv("contracts_suppliers.csv")


def load_sops() -> list[dict[str, str]]:
    """Loads SOPs and lessons learned from data/sops.csv."""
    return _read_csv("sops.csv")


def load_decisions_log() -> list[dict[str, Any]]:
    """
    Loads persisted human decisions from decisions_log.jsonl (newest first).
    Safely ignores empty or malformed lines.
    """
    if not LOG_FILE.exists():
        return []
    entries: list[dict[str, Any]] = []
    with open(LOG_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    entries.reverse()
    return entries


def get_contract_alerts(reference_date_str: str | None = None) -> list[dict[str, str]]:
    """
    Identifies real contract/spare-part alerts from contracts_suppliers.csv:
    - Out-of-stock spare parts
    - Missing contract/supplier data
    - Expired or expiring-soon contracts (<= 60 days)
    """
    if reference_date_str:
        today = datetime.strptime(reference_date_str, "%Y-%m-%d").date()
    else:
        today = datetime.strptime("2026-11-28", "%Y-%m-%d").date()

    alerts: list[dict[str, str]] = []
    for row in load_contracts_suppliers():
        asset_id = row.get("asset_id", "-")
        contract_id = row.get("contract_id", "-")
        expiry = (row.get("expiry_date") or "").strip()
        spare = (row.get("spare_part_status") or "").strip()
        supplier = (row.get("supplier_id") or "").strip()

        if not expiry and not supplier:
            alerts.append({
                "asset_id": asset_id,
                "contract_id": contract_id,
                "severity": "Medium",
                "message": "Contract & supplier data unavailable",
            })
            continue

        if "out of stock" in spare.lower():
            alerts.append({
                "asset_id": asset_id,
                "contract_id": contract_id,
                "severity": "High",
                "message": spare,
            })

        if expiry:
            days_left = (datetime.strptime(expiry, "%Y-%m-%d").date() - today).days
            if days_left < 0:
                alerts.append({
                    "asset_id": asset_id,
                    "contract_id": contract_id,
                    "severity": "High",
                    "message": f"Contract expired {-days_left} days ago ({expiry})",
                })
            elif days_left <= 60:
                alerts.append({
                    "asset_id": asset_id,
                    "contract_id": contract_id,
                    "severity": "Medium",
                    "message": f"Contract expires in {days_left} days ({expiry})",
                })
    return alerts


def get_dashboard_metrics(session_cases: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """
    Computes real-time dashboard metrics from CSV registries, decisions_log.jsonl,
    and session-analyzed cases.
    """
    assets = load_assets()
    history = load_maintenance_history()
    sops = load_sops()
    decisions = load_decisions_log()
    session_cases = session_cases or []

    decided_case_ids = {d.get("case_id") for d in decisions if d.get("case_id")}

    ready_cases = [c for c in session_cases if c.get("status") == "ready_for_human_review"]
    high_risk_cases = [c for c in ready_cases if c.get("risk_level") == "High"]
    pending_decisions = [
        c for c in ready_cases
        if c.get("case_id") not in decided_case_ids and not c.get("decision_logged")
    ]
    insufficient_or_blocked = [
        c for c in session_cases if c.get("status") in ("needs_info", "out_of_scope", "blocked_policy")
    ]

    # Distributions
    asset_crit_counts = Counter(a.get("criticality", "Unknown") for a in assets)
    session_risk_counts = Counter(
        c.get("risk_level", "Other") for c in ready_cases
    )
    decision_counts = Counter(d.get("decision", "unknown") for d in decisions)

    return {
        "total_assets": len(assets),
        "high_criticality_assets": asset_crit_counts.get("High", 0),
        "total_historical_incidents": len(history),
        "total_sops": len(sops),
        "session_analyzed_count": len(session_cases),
        "ready_cases_count": len(ready_cases),
        "high_risk_cases_count": len(high_risk_cases),
        "pending_decisions_count": len(pending_decisions),
        "insufficient_or_blocked_count": len(insufficient_or_blocked),
        "logged_decisions_count": len(decisions),
        "asset_criticality_distribution": {
            "High": asset_crit_counts.get("High", 0),
            "Medium": asset_crit_counts.get("Medium", 0),
            "Low": asset_crit_counts.get("Low", 0),
        },
        "session_risk_distribution": {
            "High": session_risk_counts.get("High", 0),
            "Medium": session_risk_counts.get("Medium", 0),
            "Low": session_risk_counts.get("Low", 0),
        },
        "decision_distribution": {
            "accept": decision_counts.get("accept", 0),
            "modify": decision_counts.get("modify", 0),
            "reject": decision_counts.get("reject", 0),
            "need_info": decision_counts.get("need_info", 0),
        },
    }


def filter_decisions(
    decisions: list[dict[str, Any]],
    search_query: str = "",
    decision_filter: str = "All",
) -> list[dict[str, Any]]:
    """Filters persisted decisions by search query (case_id, note, recommendation) and decision type."""
    q = (search_query or "").strip().lower()
    out: list[dict[str, Any]] = []
    for d in decisions:
        if decision_filter != "All" and d.get("decision") != decision_filter:
            continue
        if q:
            haystack = " ".join([
                str(d.get("case_id", "")),
                str(d.get("note", "")),
                str(d.get("recommendation", "")),
                str(d.get("decision", "")),
            ]).lower()
            if q not in haystack:
                continue
        out.append(d)
    return out
