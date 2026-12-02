"""
confidence.py - درجة ثقة الأدلة + قاعدة التصعيد للإنسان.

مهم: هذه ليست احتمال نجاح ولا احتمال تعطل. هي نسبة (عناصر الدليل المتوفرة / المطلوبة)
وكل عنصر مفسَّر، حتى يمكن للمحكّم فحصه. العتبة ثابتة ومعلنة.
"""
CONFIDENCE_THRESHOLD = 0.67   # أقل من هذا → تصعيد إلزامي

EVIDENCE_ITEMS = [
    ("history_match", "توجد حالات سابقة مشابهة"),
    ("outcome_known", "نتيجة معروفة لحالة سابقة على نفس الأصل"),
    ("sop_match", "يوجد إجراء/درس مستفاد ذو صلة"),
    ("contract_data", "بيانات العقد والمورد متاحة"),
    ("spare_part_known", "حالة قطعة الغيار معروفة"),
    ("fluid_known", "نوع السائل/الوسط مذكور في البلاغ"),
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
    """يقرر هل يلزم تصعيد، ولمن، ولماذا. القرار النهائي دائماً بيد الإنسان."""
    reasons, to = [], set()
    if confidence["score"] < confidence["threshold"]:
        reasons.append(f"ثقة الأدلة {confidence['found']}/{confidence['total']} أقل من العتبة")
        to.add("مهندس الموثوقية")
    for o in objections:
        if o.get("code") == "hse_required":
            reasons.append("السائل هيدروكربوني: يلزم إبلاغ HSE قبل أي عمل")
            to.add("مسؤول السلامة HSE")
        elif o.get("code") == "fluid_unknown":
            reasons.append("يلزم تحقق السلامة (نوع السائل) قبل أي عمل")
            to.add("مسؤول السلامة HSE")
    return {"required": bool(reasons), "reasons": reasons, "to": sorted(to)}
