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
    mentioned = any(w in text.lower() for w in ["hydrocarbon", "crude", "water", "gas", "هيدروكربون"])

    missing = []
    if not asset_id:
        missing.append("asset_id")
    if not symptom:
        missing.append("symptom")
    asset = tools.get_asset(asset_id) if asset_id else {"found": False}
    if asset_id and not asset["found"]:
        missing.append("asset_not_in_registry")

    # نوع السائل يُحدَّد من سجل الأصول (المصدر الموثوق)، وإلا من نص البلاغ إن ذُكر
    reg = asset.get("asset") or {}
    fluid_type = reg.get("fluid_type") or None
    hydrocarbon = ((reg.get("hydrocarbon") or "").lower() == "yes") if fluid_type else None
    fluid_known = bool(fluid_type) or mentioned

    state["intake"] = {
        "asset_id": asset_id, "symptom": symptom, "fluid_known": fluid_known,
        "fluid_type": fluid_type, "hydrocarbon": hydrocarbon,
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
    atype = (i.get("asset") or {}).get("asset_type", "")
    kind = next((k for k in ("pump", "compressor") if k in atype), None)
    # الإجراء ينطبق فقط على نوع الأصل المعني (أو على الجميع)
    sops = [d for d in sops if d.get("applies_to", "any") in ("any", kind)]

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
    risk = tools.assess_risk(i["asset"], mem["cases"], contract, i["symptom"])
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
    """يفحص التوصية: كل اعتراض له مصدر، أو يُوسم needs_verification. ثم يقترح صيغة معدّلة."""
    i, mem, risk = state["intake"], state["memory"], state["risk"]
    c = risk["contract"]
    rec = state["recommendation"].lower()
    replaces_part = "seal" in rec or "replace" in rec
    objections = []

    def add(code, title, detail, source, kind="objection"):
        objections.append({"code": code, "type": kind, "title": title, "detail": detail,
                           "source": source or "insufficient evidence"})

    # 1) نفس الإجراء فشل سابقاً على نفس الأصل
    for case in mem["cases"]:
        if (case["same_asset"] and "seal" in rec and "recurred" in case["outcome"].lower()):
            add("repeat_failure", "نفس الإجراء فشل سابقاً على نفس الأصل",
                f"{case['incident_id']}: {case['action_taken']} -> {case['outcome']}",
                case["source"])

    # 2) درس مستفاد: تكرار العطل
    for d in mem["sops"]:
        if d["document_id"].startswith("LL-") and sum(c_["same_asset"] for c_ in mem["cases"]) >= 2:
            add("root_cause", "تكرار العطل يشير غالباً لسبب جذري", d["text"], d["source"])

    # 3) قطعة غيار غير متوفرة (تهم فقط إذا التوصية تتضمن استبدالاً)
    if replaces_part and "out of stock" in (c.get("spare_part_status") or "").lower():
        add("spare_part", "التوصية تفترض توفر القطعة", c["spare_part_status"], c["source"])

    # 4) عقد قريب الانتهاء أو منتهٍ
    d = c.get("days_to_expiry")
    if d is not None and d < 0:
        add("contract_expiry", "عقد الصيانة منتهٍ", f"انتهى {c['expiry_date']} (منذ {-d} يوم)", c["source"])
    elif d is not None and d <= 60:
        add("contract_expiry", "عقد الصيانة قريب الانتهاء",
            f"ينتهي {c['expiry_date']} (بعد {d} يوم)", c["source"])

    # 5) سلامة: السائل محدَّد من سجل الأصول، والإجراء يشترط HSE عند الهيدروكربون
    for doc in mem["sops"]:
        if (doc.get("hse_if_hydrocarbon") or "").lower() == "yes" and replaces_part:
            if i.get("hydrocarbon") is True:
                add("hse_required", "السائل هيدروكربون: يلزم إبلاغ HSE قبل العمل",
                    f"سائل الأصل: {i['fluid_type']} (assets.csv). الإجراء {doc['document_id']} يشترط إبلاغ HSE عند الهيدروكربون.",
                    f"{doc['source']}; assets.csv:{i['asset_id']}", kind="safety_requirement")
            elif i.get("hydrocarbon") is None:
                add("fluid_unknown", "يلزم التحقق من نوع السائل قبل العمل",
                    "الإجراء يشترط إبلاغ HSE إذا كان السائل هيدروكربون؛ نوع السائل غير معروف. راجع مختص السلامة.",
                    doc["source"], kind="needs_verification")
            # سائل غير هيدروكربوني: لا يلزم إبلاغ HSE وفق هذا الإجراء

    # 6) نتائج غير معروفة / بيانات ناقصة
    # نتيجة مجهولة تُعد اعتراضاً فقط إذا لا يوجد دليل معروف النتيجة على نفس الأصل
    has_known_same_asset = any(cs["same_asset"] and cs["outcome_known"] for cs in mem["cases"])
    for case in mem["cases"]:
        if not case["outcome_known"] and not has_known_same_asset:
            add("unknown_outcome", "حالة مشابهة بنتيجة غير معروفة",
                f"{case['incident_id']} لا يمكن اعتبارها دليل نجاح", case["source"],
                kind="needs_verification")
    if not c.get("available"):
        add("contract_missing", "بيانات العقد/المورد غير متاحة",
            "لا يمكن تقييم مخاطر المورد أو الانتهاء", None, kind="needs_verification")
    if mem["no_history"]:
        add("no_history", "لا توجد سجلات مطابقة",
            "لا يوجد تاريخ أعطال لهذا الأصل؛ لم يتم اختراع أي تاريخ", None, kind="needs_verification")

    state["red_team"] = {"objections": objections}
    return state


# ------------------------------------------------------------ 4b) الحل المقترح
def revise_recommendation(state: dict) -> dict:
    """
    يحوّل اعتراضات Red Team إلى «حل مقترح» واضح: جملة حل + خطة مرحلية (قبل البدء، تشخيص، تنفيذ، تجهيز، بيانات).
    كل خطوة مرتبطة باعتراضها ومصدرها. قواعد حتمية، لا اختراع. القرار (موافقة/رفض) بيد الإنسان.
    """
    objections = state["red_team"]["objections"]
    mem, c = state["memory"], state["risk"]["contract"]
    by = {o["code"]: o for o in objections}
    initial = state["recommendation"]
    rec_l = initial.lower()
    replaces_part = "seal" in rec_l or "replace" in rec_l
    root = "repeat_failure" in by or "root_cause" in by
    steps = []

    def step(phase, code, action, source=None):
        o = by[code]
        steps.append({"phase": phase, "action": action, "because": o["title"],
                      "source": source or o["source"]})

    # 1) قبل البدء: السلامة
    if "hse_required" in by:
        ft = state["intake"].get("fluid_type")
        step("قبل البدء", "hse_required",
             f"السائل ({ft}) هيدروكربوني: أبلغوا HSE قبل بدء العمل، واتبعوا خطوات العزل والأمان في الإجراء المعتمد.")
    if "fluid_unknown" in by:
        step("قبل البدء", "fluid_unknown",
             "أكّدوا نوع السائل، وإذا كان هيدروكربوناً أبلغوا HSE قبل بدء العمل.")

    # 2) التشخيص: السبب الجذري
    realign_case = next((cs for cs in mem["cases"] if cs["same_asset"]
                         and "realign" in cs["action_taken"].lower() and cs["outcome_known"]), None)
    if root:
        code = "repeat_failure" if "repeat_failure" in by else "root_cause"
        extra = ""
        if realign_case:
            extra = (f" (الحالة {realign_case['incident_id']} شملت إعادة ضبط المحور ونتيجتها: "
                     f"{realign_case['outcome']}؛ حالة مشابهة وليست دليل نجاح مضمون)")
        step("التشخيص", code,
             "افحصوا محاذاة المحور وحالة المحمل ومنحنى الاهتزاز لتحديد السبب الجذري." + extra)

    # 3) التنفيذ: الإجراء الأصلي بعد معالجة السبب
    if root and replaces_part:
        src = (realign_case["source"] if realign_case else by[
            "repeat_failure" if "repeat_failure" in by else "root_cause"]["source"])
        step("التنفيذ", "repeat_failure" if "repeat_failure" in by else "root_cause",
             "استبدلوا الـ seal بعد معالجة السبب الجذري (مثل ضبط المحور إن ثبت الانحراف)، وليس استبدالاً وحده.",
             source=src)

    # 4) التجهيز: قطع الغيار والعقد
    if "spare_part" in by:
        step("التجهيز", "spare_part",
             f"ابدؤوا طلب قطعة الغيار الآن ({c.get('spare_part_status')}) وخطّطوا للعمل حسب موعد التوريد.")
    if "contract_expiry" in by:
        step("التجهيز", "contract_expiry",
             f"راجعوا مع مسؤول العقود تجديد/تمديد العقد قبل انتهائه ({c.get('expiry_date')}) حتى لا يتعطل الطلب أو الدعم.")

    # 5) فجوات البيانات
    if "unknown_outcome" in by:
        step("استيفاء البيانات", "unknown_outcome",
             "لا تعتبروا الحالات ذات النتيجة المجهولة دليل نجاح، وتحققوا من نتيجتها إن أمكن.")
    if "contract_missing" in by:
        step("استيفاء البيانات", "contract_missing",
             "احصلوا على بيانات العقد والمورد وقطع الغيار قبل اعتماد القرار.")
    if "no_history" in by:
        step("استيفاء البيانات", "no_history",
             "اجمعوا بيانات إضافية عن الأصل (فحص ميداني وسجل التشغيل) قبل اعتماد توصية.")

    # جملة الحل المقترح
    if not steps:
        headline = f"الحل المقترح: {initial}. لا اعتراضات من Red Team."
    elif root and replaces_part:
        tail = []
        if "hse_required" in by:
            tail.append("إبلاغ HSE (السائل هيدروكربوني)")
        if "fluid_unknown" in by:
            tail.append("تأكيد نوع السائل مع HSE")
        if "spare_part" in by:
            tail.append("توفر قطعة الغيار")
        tail_txt = (" وذلك بعد " + " و".join(tail)) if tail else ""
        headline = ("الحل المقترح: لا تستبدلوا الـ seal وحده. افحصوا المحاذاة والمحمل أولاً، ثم استبدلوه "
                    "مع معالجة السبب الجذري" + tail_txt + ".")
    elif root:
        headline = f"الحل المقترح: {initial}، مع إضافة فحص المحاذاة وحالة المحمل أولاً لتحديد السبب الجذري."
    elif any(k in by for k in ("no_history", "contract_missing", "unknown_outcome")):
        headline = (f"لا يوجد دليل كافٍ لاعتماد «{initial}» الآن. الحل المقترح: استيفاء الخطوات التالية "
                    f"أولاً، ثم إعادة التحليل.")
    else:
        headline = f"الحل المقترح: {initial} بعد استيفاء الخطوات التالية."

    state["revised"] = {
        "headline": headline,
        "summary": headline,          # للتوافق مع الواجهة
        "steps": steps,
        "requires_approval": True,
        "decision_prompt": "هل توافق على هذا الحل المقترح؟",
    }
    return state
