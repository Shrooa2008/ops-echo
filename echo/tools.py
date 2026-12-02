"""
tools.py - الأدوات (Tools) التي تستدعيها الوكلاء.
كل أداة = دالة عادية + وصف JSON Schema في TOOL_SCHEMAS
(جاهز لـ function calling في watsonx / IBM Bob).
كل نتيجة ترجع مع مصدرها (source) حتى يمكن تتبع الدليل.
"""
import csv
import json
import os
import re
from datetime import date, datetime
from pathlib import Path

# تاريخ مرجعي ثابت للبيانات التجريبية (يجعل النتائج قابلة للتكرار). غيّره بمتغير ECHO_TODAY=YYYY-MM-DD
REFERENCE_DATE = datetime.strptime(os.getenv("ECHO_TODAY", "2026-11-28"), "%Y-%m-%d").date()

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LOG_FILE = Path(__file__).resolve().parent.parent / "decisions_log.jsonl"


def _read_csv(name):
    with open(DATA_DIR / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _tokens(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _score(query, text):
    """تشابه بسيط (Jaccard) - بديل خفيف لـ RAG بدون مكتبات."""
    q, t = _tokens(query), _tokens(text)
    return len(q & t) / len(q | t) if q and t else 0.0


# ---------------------------------------------------------------- Tool 1
def get_asset(asset_id: str) -> dict:
    """يرجع بيانات الأصل أو found=False."""
    for row in _read_csv("assets.csv"):
        if row["asset_id"].upper() == asset_id.upper():
            return {"found": True, "asset": row, "source": "assets.csv"}
    return {"found": False, "asset_id": asset_id, "source": "assets.csv"}


# ---------------------------------------------------------------- Tool 2
def search_maintenance_history(asset_id: str, query: str, top_k: int = 3) -> dict:
    """
    يبحث في سجل الأعطال: نفس الأصل أولاً، ثم أصول من نفس النوع.
    كل نتيجة فيها similarity + same_asset + المصدر.
    """
    asset = get_asset(asset_id)
    asset_type = asset["asset"]["asset_type"] if asset["found"] else None
    types = {a["asset_id"]: a["asset_type"] for a in _read_csv("assets.csv")}
    results = []
    for r in _read_csv("maintenance_history.csv"):
        same_asset = r["asset_id"].upper() == asset_id.upper()
        same_type = asset_type is not None and types.get(r["asset_id"]) == asset_type
        if not (same_asset or same_type):
            continue
        sim = _score(query, r["description"] + " " + r["action_taken"])
        if sim == 0:
            continue
        results.append({
            **r,
            "similarity": round(sim, 2),
            "same_asset": same_asset,
            "source": r["evidence_ref"],
        })
    results.sort(key=lambda x: (x["same_asset"], x["similarity"]), reverse=True)
    return {"count": len(results[:top_k]), "cases": results[:top_k]}


# ---------------------------------------------------------------- Tool 3
def search_sops(query: str, top_k: int = 3) -> dict:
    """يبحث في الإجراءات والدروس المستفادة ويرجع المقطع مع المصدر."""
    hits = []
    for r in _read_csv("sops.csv"):
        sim = _score(query, r["title"] + " " + r["text"])
        if sim > 0:
            hits.append({**r, "similarity": round(sim, 2)})
    hits.sort(key=lambda x: x["similarity"], reverse=True)
    return {"count": len(hits[:top_k]), "documents": hits[:top_k]}


# ---------------------------------------------------------------- Tool 4
def get_contract_supplier(asset_id: str, today: date | None = None) -> dict:
    """
    يرجع العقد والمورد وقطع الغيار. إذا الحقول فاضية يقول available=False
    ولا يستنتج شيء (معيار القبول: لا نخترع تاريخ انتهاء).
    """
    today = today or REFERENCE_DATE
    for r in _read_csv("contracts_suppliers.csv"):
        if r["asset_id"].upper() == asset_id.upper():
            expiry = r["expiry_date"].strip()
            days_left = None
            if expiry:
                days_left = (datetime.strptime(expiry, "%Y-%m-%d").date() - today).days
            return {
                "available": bool(expiry or r["supplier_id"]),
                "contract_id": r["contract_id"],
                "supplier_id": r["supplier_id"] or None,
                "expiry_date": expiry or None,
                "days_to_expiry": days_left,
                "delay_history": r["delay_history"] or None,
                "spare_part_status": r["spare_part_status"] or None,
                "source": f"contracts_suppliers.csv:{r['contract_id']}",
            }
    return {"available": False, "asset_id": asset_id, "source": "contracts_suppliers.csv"}


# ---------------------------------------------------------------- Tool 5
def assess_risk(asset: dict, history: list, contract: dict, symptom: str | None = None) -> dict:
    """
    تقييم خطر تفسيري (Low / Medium / High) بقواعد واضحة - ليس احتمال تعطل.
    كل نقطة لها سبب مكتوب، وأي بيانات ناقصة تُذكر صراحة.
    """
    points, factors, unknowns = 0, [], []

    if asset.get("criticality") == "High":
        points += 2
        factors.append("الأصل حرج (criticality=High)")

    if (asset.get("hydrocarbon") or "").lower() == "yes" and symptom == "leak":
        points += 2
        factors.append(f"تسرب في أصل يحمل سائلاً هيدروكربونياً ({asset.get('fluid_type')})")

    repeats = [h for h in history if h["same_asset"]]
    if len(repeats) >= 2:
        points += 2
        factors.append(f"{len(repeats)} حوادث سابقة مشابهة على نفس الأصل")

    if not contract.get("available"):
        unknowns.append("بيانات العقد/المورد غير متاحة")
    else:
        d = contract.get("days_to_expiry")
        if d is not None and d < 0:
            points += 1
            factors.append(f"عقد الصيانة منتهٍ منذ {-d} يوم")
        elif d is not None and d <= 60:
            points += 1
            factors.append(f"عقد الصيانة ينتهي خلال {d} يوم")
        if "late" in (contract.get("delay_history") or "").lower():
            points += 1
            factors.append(f"تأخر مورد: {contract['delay_history']}")
        sp = (contract.get("spare_part_status") or "").lower()
        if "out of stock" in sp:
            points += 2
            factors.append(f"قطعة الغيار غير متوفرة ({contract['spare_part_status']})")
        elif not sp:
            unknowns.append("حالة قطع الغيار غير معروفة")

    level = "High" if points >= 5 else "Medium" if points >= 3 else "Low"
    caveat = None
    if level == "Low" and unknowns:
        caveat = ("مستوى الخطر منخفض لأن عوامل الخطر المعروفة قليلة، وليس لأن الأصل آمن. بيانات ناقصة: "
                  + "؛ ".join(unknowns))
    return {"level": level, "points": points, "factors": factors, "unknowns": unknowns, "caveat": caveat}


# ---------------------------------------------------------------- Tool 6
def log_decision(case_id: str, decision: str, note: str, recommendation: str,
                 actual_outcome: str | None = None) -> dict:
    """يسجل قرار الإنسان (قبول/تعديل/رفض/طلب معلومات) في الذاكرة."""
    assert decision in {"accept", "modify", "reject", "need_info"}
    entry = {
        "case_id": case_id,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "decision": decision,
        "note": note,
        "recommendation": recommendation,
        "actual_outcome": actual_outcome,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return {"logged": True, "entry": entry}


# ---------------------------------------------------------------- Registry
TOOLS = {
    "get_asset": get_asset,
    "search_maintenance_history": search_maintenance_history,
    "search_sops": search_sops,
    "get_contract_supplier": get_contract_supplier,
    "assess_risk": assess_risk,
    "log_decision": log_decision,
}

TOOL_SCHEMAS = [
    {"name": "get_asset", "description": "Get asset details by asset_id.",
     "parameters": {"type": "object", "properties": {"asset_id": {"type": "string"}}, "required": ["asset_id"]}},
    {"name": "search_maintenance_history",
     "description": "Find similar past incidents for an asset (same asset first, then same asset type). Returns sources.",
     "parameters": {"type": "object", "properties": {
         "asset_id": {"type": "string"}, "query": {"type": "string"}, "top_k": {"type": "integer"}},
         "required": ["asset_id", "query"]}},
    {"name": "search_sops", "description": "Search SOPs and lessons learned. Returns cited sections.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}, "top_k": {"type": "integer"}},
                    "required": ["query"]}},
    {"name": "get_contract_supplier",
     "description": "Get contract, supplier delay and spare part status for an asset. Never infers missing data.",
     "parameters": {"type": "object", "properties": {"asset_id": {"type": "string"}}, "required": ["asset_id"]}},
    {"name": "log_decision", "description": "Record the human decision after review.",
     "parameters": {"type": "object", "properties": {
         "case_id": {"type": "string"},
         "decision": {"type": "string", "enum": ["accept", "modify", "reject", "need_info"]},
         "note": {"type": "string"}, "recommendation": {"type": "string"}},
         "required": ["case_id", "decision", "note", "recommendation"]}},
]
