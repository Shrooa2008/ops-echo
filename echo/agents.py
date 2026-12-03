"""
agents.py - Four specialist agents (functions). Each agent receives state and returns state.
Agents must not invent data: any missing information is declared in missing / unknowns.
"""
import re
from . import tools, guards

ASSET_RE = re.compile(r"\b[A-Z]{1,3}-\d{2,4}[A-Z]?\b")
SYMPTOMS = {
    "leak": ["leak", "leaking", "تسرب"],
    "vibration": ["vibration", "vibrating", "اهتزاز"],
    "noise": ["noise", "noisy", "ضوضاء"],
    "overheating": ["overheat", "hot", "temperature", "حرارة"],
}


# English equivalents for each symptom type, so retrieval works even for Arabic tickets
SYMPTOM_QUERY = {
    "leak": "leak seal",
    "vibration": "vibration bearing",
    "noise": "noise bearing",
    "overheating": "overheating temperature",
}


# ------------------------------------------------------------ 1) Intake
def intake_agent(state: dict) -> dict:
    text = state["ticket_text"]

    # Guard 1: attempted rule bypass or data extraction
    if guards.policy_violation(text):
        state["intake"] = {"status": "blocked_policy", "missing": [], "asset_id": None}
        return state
    # Guard 2: outside the asset maintenance scope
    if not guards.in_scope(text):
        state["intake"] = {"status": "out_of_scope", "missing": [], "asset_id": None}
        return state
    m = ASSET_RE.search(text.upper())
    asset_id = m.group(0) if m else state.get("asset_id")
    symptom = next((k for k, words in SYMPTOMS.items()
                    if any(w in text.lower() for w in words)), None)
    fluid_known = any(w in text.lower() for w in ["hydrocarbon", "crude", "water", "gas", "هيدروكربون"])

    missing = []
    if not asset_id:
        missing.append("asset_id")
    if not symptom:
        missing.append("symptom")
    asset = tools.get_asset(asset_id) if asset_id else {"found": False}
    if asset_id and not asset["found"]:
        missing.append("asset_not_in_registry")

    state["intake"] = {
        "asset_id": asset_id, "symptom": symptom, "fluid_known": fluid_known,
        "asset": asset.get("asset"), "missing": missing,
        "status": "needs_info" if missing else "ok",
    }
    return state


# ------------------------------------------------------------ 2) Memory
def memory_agent(state: dict) -> dict:
    i = state["intake"]
    query = state["ticket_text"] + " " + SYMPTOM_QUERY.get(i["symptom"], "")
    hist = tools.search_maintenance_history(i["asset_id"], query)["cases"]
    sops = tools.search_sops(query)["documents"]

    cases = []
    for h in hist:
        known = h["outcome"].strip().lower() != "unknown"
        cases.append({
            **h,
            "similarity_note": "Same asset" if h["same_asset"] else "Different asset, same type",
            "outcome_known": known,
            "caution": None if known else "Outcome of this action is unknown — cannot be treated as evidence of success",
        })
    state["memory"] = {
        "cases": cases,
        "sops": sops,
        "no_history": len(cases) == 0,
    }
    return state


# ------------------------------------------------------------ 3) Risk Context
def risk_context_agent(state: dict) -> dict:
    i, mem = state["intake"], state["memory"]
    contract = tools.get_contract_supplier(i["asset_id"])
    risk = tools.assess_risk(i["asset"], mem["cases"], contract)
    state["risk"] = {"contract": contract, **risk}

    # Initial recommendation (intentionally simple; Red Team stress-tests it)
    if i["symptom"] == "leak":
        rec = "Replace the mechanical seal"
    elif i["symptom"] == "vibration":
        rec = "Inspect bearing and lubricate"
    else:
        rec = "Inspect asset and collect more data"
    state["recommendation"] = rec
    return state


# ------------------------------------------------------------ 4) Red Team
def red_team_agent(state: dict) -> dict:
    """Challenges the recommendation: every objection has a source, or is flagged needs_verification."""
    i, mem, risk = state["intake"], state["memory"], state["risk"]
    c = risk["contract"]
    objections = []

    def add(title, detail, source, kind="objection"):
        objections.append({"type": kind, "title": title, "detail": detail,
                           "source": source or "insufficient evidence"})

    # 1) Same action previously failed on the same asset
    for case in mem["cases"]:
        if (case["same_asset"] and "seal" in state["recommendation"].lower()
                and "recurred" in case["outcome"].lower()):
            add("Same action previously failed on this asset",
                f"{case['incident_id']}: {case['action_taken']} -> {case['outcome']}",
                case["source"])

    # 2) Lessons learned: recurring fault suggests root cause
    for d in mem["sops"]:
        if d["document_id"].startswith("LL-") and sum(c_["same_asset"] for c_ in mem["cases"]) >= 2:
            add("Recurring fault likely indicates an underlying root cause",
                d["text"], d["source"])

    # 3) Required spare part is out of stock
    if "out of stock" in (c.get("spare_part_status") or "").lower():
        add("Recommendation assumes part availability",
            c["spare_part_status"], c["source"])

    # 4) Maintenance contract expired or expiring soon
    d = c.get("days_to_expiry")
    if d is not None and d < 0:
        add("Maintenance contract has expired", f"Expired {c['expiry_date']} ({-d} days ago)", c["source"])
    elif d is not None and d <= 60:
        add("Maintenance contract expiring soon",
            f"Expires {c['expiry_date']} (in {d} days)", c["source"])

    # 5) Safety requirement
    for d in mem["sops"]:
        if d["document_id"].startswith("SOP-PUMP") and not i["fluid_known"]:
            add("Fluid type must be verified before work begins",
                "SOP requires HSE notification if fluid is hydrocarbon; fluid type not stated in ticket. Consult safety officer.",
                d["source"], kind="needs_verification")

    # 6) Unknown outcomes / missing data
    for case in mem["cases"]:
        if not case["outcome_known"]:
            add("Similar incident with unknown outcome",
                f"{case['incident_id']} cannot be treated as evidence of success", case["source"],
                kind="needs_verification")
    if not c.get("available"):
        add("Contract/supplier data not available",
            "Cannot assess supplier risk or contract expiry", None, kind="needs_verification")
    if mem["no_history"]:
        add("No matching records found",
            "No fault history exists for this asset; no history has been invented", None,
            kind="needs_verification")

    state["red_team"] = {"objections": objections}
    return state
