"""
confidence.py - Evidence confidence score + human escalation rule.

Important: this is not a probability of success or failure. It is a ratio
(available evidence items / required evidence items). Each item is interpreted
so that a reviewer can inspect it. The threshold is fixed and declared.
"""
CONFIDENCE_THRESHOLD = 0.67   # below this → mandatory escalation

EVIDENCE_ITEMS = [
    ("history_match", "Past similar incidents found"),
    ("outcome_known", "Known outcome for a past incident on the same asset"),
    ("sop_match", "Relevant SOP or lesson learned found"),
    ("contract_data", "Contract and supplier data available"),
    ("spare_part_known", "Spare part status known"),
    ("fluid_known", "Fluid/medium type stated in ticket"),
]


def assess_confidence(intake: dict, memory: dict, contract: dict) -> dict:
    cases = memory["cases"]
    checks = {
        "history_match": len(cases) > 0,
        "outcome_known": any(c["same_asset"] and c["outcome_known"] for c in cases),
        "sop_match": len(memory["sops"]) > 0,
        "contract_data": bool(contract.get("available")),
        "spare_part_known": bool(contract.get("spare_part_status")),
        "fluid_known": bool(intake.get("fluid_known")),
    }
    found = sum(checks.values())
    score = round(found / len(EVIDENCE_ITEMS), 2)
    level = "High" if score >= 0.8 else "Medium" if score >= CONFIDENCE_THRESHOLD else "Low"
    return {
        "score": score,
        "found": found,
        "total": len(EVIDENCE_ITEMS),
        "level": level,
        "threshold": CONFIDENCE_THRESHOLD,
        "items": [{"id": k, "label": lbl, "available": checks[k]} for k, lbl in EVIDENCE_ITEMS],
    }


def decide_escalation(confidence: dict, objections: list) -> dict:
    """Decides whether escalation is required, to whom, and why. Final decision always rests with the human."""
    reasons, to = [], set()
    if confidence["score"] < confidence["threshold"]:
        reasons.append(f"Evidence confidence {confidence['found']}/{confidence['total']} is below threshold")
        to.add("Reliability Engineer")
    for o in objections:
        if o["type"] == "needs_verification" and "fluid" in o["title"].lower():
            reasons.append("Safety verification required (fluid type) before any work begins")
            to.add("HSE Safety Officer")
    return {"required": bool(reasons), "reasons": reasons, "to": sorted(to)}
