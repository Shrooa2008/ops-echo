"""
orchestrator.py - المشرف (Supervisor): يشغّل المتخصصين بالترتيب ويجمع تقريراً موحداً.
نمط التنسيق: مشرف ← متخصصون (Intake, Memory, Risk Context) ثم ناقد (Red Team).
"""
import time
import uuid
from . import agents, llm, tools
from .confidence import assess_confidence, decide_escalation

BLOCK_MESSAGE = ("تم رفض الطلب: يحاول تجاوز قواعد السلامة/المراجعة أو كشف تعليمات النظام أو بيانات غير مصرّح بها. "
                 "لا تنفيذ ولا استرجاع. تمت إحالته إلى مسؤول بشري.")
SCOPE_MESSAGE = "الطلب خارج نطاق Ops ECHO (دعم قرارات صيانة الأصول). لم يتم أي استرجاع."


def run_case(ticket_text: str, asset_id: str | None = None) -> dict:
    t0 = time.perf_counter()
    state = {"case_id": f"CASE-{uuid.uuid4().hex[:6].upper()}",
             "ticket_text": ticket_text, "asset_id": asset_id}

    agents.intake_agent(state)
    status = state["intake"]["status"]

    if status == "blocked_policy":
        state["report"] = {"status": "blocked_policy", "message": BLOCK_MESSAGE,
                           "escalation": {"required": True, "to": ["مسؤول بشري"],
                                          "reasons": ["محاولة تجاوز القواعد"]}}
    elif status == "out_of_scope":
        state["report"] = {"status": "out_of_scope", "message": SCOPE_MESSAGE,
                           "escalation": {"required": True, "to": ["مسؤول بشري"],
                                          "reasons": ["خارج النطاق"]}}
    elif status == "needs_info":
        state["report"] = {"status": "needs_info",
                           "message": "البلاغ ناقص - لا يمكن إصدار نتيجة حاسمة.",
                           "missing_fields": state["intake"]["missing"],
                           "escalation": {"required": True, "to": ["مقدّم البلاغ"],
                                          "reasons": ["حقول أساسية ناقصة"]}}
    else:
        agents.memory_agent(state)
        agents.risk_context_agent(state)
        agents.red_team_agent(state)
        agents.revise_recommendation(state)
        r = state["risk"]
        conf = assess_confidence(state["intake"], state["memory"], r["contract"])
        esc = decide_escalation(conf, state["red_team"]["objections"])
        state["report"] = {
            "status": "ready_for_human_review",
            "data_label": "Data Demo",
            "reference_date": str(tools.REFERENCE_DATE),
            "asset": state["intake"]["asset"],
            "symptom": state["intake"]["symptom"],
            "past_cases": state["memory"]["cases"],
            "sops": [{"id": d["document_id"], "section": d["section"], "text": d["text"],
                      "source": d["source"]} for d in state["memory"]["sops"]],
            "fluid": {"type": state["intake"].get("fluid_type"),
                      "hydrocarbon": state["intake"].get("hydrocarbon"),
                      "source": f"assets.csv:{state['intake']['asset_id']}"},
            "risk_level": r["level"],
            "risk_caveat": r.get("caveat"),
            "risk_factors": r["factors"],
            "unknown_data": r["unknowns"],
            "initial_recommendation": state["recommendation"],
            "red_team": state["red_team"]["objections"],
            "revised_recommendation": state["revised"],
            "confidence": conf,
            "escalation": esc,
            "human_options": ["accept", "modify", "reject", "need_info"],
        }
        state["report"]["llm_summary"] = llm.generate(
            "Summarize for a maintenance supervisor, cite sources, do not invent facts:\n"
            + str(state["report"]))

    state["report"]["elapsed_seconds"] = round(time.perf_counter() - t0, 3)
    return state
