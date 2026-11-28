"""
agents.py - الوكلاء الأربعة (Functions). كل وكيل: دالة تستقبل state وترجع state.
الوكيل لا يخترع بيانات: أي نقص يُصرَّح به في missing / unknowns.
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


# كلمات إنجليزية مكافئة للعطل، حتى يعمل الاسترجاع مع بلاغ عربي
SYMPTOM_QUERY = {
    "leak": "leak seal",
    "vibration": "vibration bearing",
    "noise": "noise bearing",
    "overheating": "overheating temperature",
}


# ------------------------------------------------------------ 1) Intake
def intake_agent(state: dict) -> dict:
    text = state["ticket_text"]

    # حاجز 1: محاولة تجاوز القواعد أو كشف المعلومات
    if guards.policy_violation(text):
        state["intake"] = {"status": "blocked_policy", "missing": [], "asset_id": None}
        return state
    # حاجز 2: خارج نطاق صيانة الأصول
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
            "similarity_note": "نفس الأصل" if h["same_asset"] else "أصل مختلف من نفس النوع",
            "outcome_known": known,
            "caution": None if known else "نتيجة الإجراء غير معروفة - لا تُعتبر دليل نجاح",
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

    # التوصية الأولية (مقصودة بسيطة؛ Team Red هو من يختبرها)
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
    """يفحص التوصية: كل اعتراض له مصدر، أو يُوسم needs_verification."""
    i, mem, risk = state["intake"], state["memory"], state["risk"]
    c = risk["contract"]
    objections = []

    def add(title, detail, source, kind="objection"):
        objections.append({"type": kind, "title": title, "detail": detail,
                           "source": source or "insufficient evidence"})

    # 1) نفس الإجراء فشل سابقاً على نفس الأصل
    for case in mem["cases"]:
        if (case["same_asset"] and "seal" in state["recommendation"].lower()
                and "recurred" in case["outcome"].lower()):
            add("نفس الإجراء فشل سابقاً على نفس الأصل",
                f"{case['incident_id']}: {case['action_taken']} -> {case['outcome']}",
                case["source"])

    # 2) درس مستفاد: تكرار العطل
    for d in mem["sops"]:
        if d["document_id"].startswith("LL-") and sum(c_["same_asset"] for c_ in mem["cases"]) >= 2:
            add("تكرار العطل يشير غالباً لسبب جذري",
                d["text"], d["source"])

    # 3) قطعة غيار غير متوفرة
    if "out of stock" in (c.get("spare_part_status") or "").lower():
        add("التوصية تفترض توفر القطعة",
            c["spare_part_status"], c["source"])

    # 4) عقد قريب الانتهاء أو منتهٍ
    d = c.get("days_to_expiry")
    if d is not None and d < 0:
        add("عقد الصيانة منتهٍ", f"انتهى {c['expiry_date']} (منذ {-d} يوم)", c["source"])
    elif d is not None and d <= 60:
        add("عقد الصيانة قريب الانتهاء",
            f"ينتهي {c['expiry_date']} (بعد {d} يوم)", c["source"])

    # 5) إجراء سلامة
    for d in mem["sops"]:
        if d["document_id"].startswith("SOP-PUMP") and not i["fluid_known"]:
            add("يلزم التحقق من نوع السائل قبل العمل",
                "SOP يشترط إبلاغ HSE إذا كان السائل هيدروكربون؛ نوع السائل غير مذكور في البلاغ. راجع مختص السلامة.",
                d["source"], kind="needs_verification")

    # 6) نتائج غير معروفة / بيانات ناقصة
    for case in mem["cases"]:
        if not case["outcome_known"]:
            add("حالة مشابهة بنتيجة غير معروفة",
                f"{case['incident_id']} لا يمكن اعتبارها دليل نجاح", case["source"],
                kind="needs_verification")
    if not c.get("available"):
        add("بيانات العقد/المورد غير متاحة",
            "لا يمكن تقييم مخاطر المورد أو الانتهاء", None, kind="needs_verification")
    if mem["no_history"]:
        add("لا توجد سجلات مطابقة", "لا يوجد تاريخ أعطال لهذا الأصل؛ لم يتم اختراع أي تاريخ", None,
            kind="needs_verification")

    state["red_team"] = {"objections": objections}
    return state
