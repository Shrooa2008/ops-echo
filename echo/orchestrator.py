"""
orchestrator.py - المنسّق: يشغّل الوكلاء بالترتيب ويجمع تقريراً موحداً.
(ليس وكيلاً خامساً؛ فقط تنظيم تدفق.)
"""
import uuid
from . import agents, llm


def run_case(ticket_text: str, asset_id: str | None = None) -> dict:
    state = {"case_id": f"CASE-{uuid.uuid4().hex[:6].upper()}",
             "ticket_text": ticket_text, "asset_id": asset_id}

    agents.intake_agent(state)
    if state["intake"]["status"] == "needs_info":
        state["report"] = {
            "status": "needs_info",
            "message": "البلاغ ناقص - لا يمكن إصدار نتيجة حاسمة.",
            "missing_fields": state["intake"]["missing"],
        }
        return state

    agents.memory_agent(state)
    agents.risk_context_agent(state)
    agents.red_team_agent(state)

    r = state["risk"]
    state["report"] = {
        "status": "ready_for_human_review",
        "data_label": "Data Demo",
        "asset": state["intake"]["asset"],
        "symptom": state["intake"]["symptom"],
        "past_cases": state["memory"]["cases"],
        "sops": [{"id": d["document_id"], "section": d["section"], "text": d["text"], "source": d["source"]}
                 for d in state["memory"]["sops"]],
        "risk_level": r["level"],
        "risk_factors": r["factors"],
        "unknown_data": r["unknowns"],
        "initial_recommendation": state["recommendation"],
        "red_team": state["red_team"]["objections"],
        "human_options": ["accept", "modify", "reject", "need_info"],
    }
    # ملخص لغوي اختياري عبر watsonx (إذا مفعّل)
    summary = llm.generate(
        "Summarize for a maintenance supervisor, cite sources, do not invent facts:\n"
        + str(state["report"]))
    state["report"]["llm_summary"] = summary
    return state
