"""
تشغيل العرض:
    python main.py
    python main.py "Leak detected on pump P-101"
"""
import sys
from echo.orchestrator import run_case
from echo import tools

DEFAULT = "Mechanical seal leak detected on pump P-101 near discharge, small drip, vibration slightly higher"
VALID = ["accept", "modify", "reject", "need_info"]


def show(state):
    rep = state["report"]
    print(f"\n=== {state['case_id']}  [{rep.get('data_label', 'Data Demo')}] ===")
    if rep["status"] != "ready_for_human_review":
        print(f"الحالة: {rep['status']}")
        print(rep["message"])
        if rep.get("missing_fields"):
            print("الحقول الناقصة:", ", ".join(rep["missing_fields"]))
        esc = rep["escalation"]
        print("التصعيد إلى:", "، ".join(esc["to"]), "| السبب:", "، ".join(esc["reasons"]))
        return

    a = rep["asset"]
    print(f"الأصل: {a['asset_id']} ({a['asset_type']}) | {a['location']} | criticality={a['criticality']}")
    fl = rep["fluid"]
    if fl["type"]:
        print(f"السائل: {fl['type']} ({'هيدروكربوني' if fl['hydrocarbon'] else 'غير هيدروكربوني'}) [المصدر: {fl['source']}]")
    print(f"(تاريخ مرجعي للبيانات التجريبية: {rep['reference_date']})")

    print("\n-- حالات سابقة --")
    for c in rep["past_cases"]:
        print(f" [{c['source']}] {c['date']} {c['similarity_note']}: {c['action_taken']} -> {c['outcome']}")
        if c["caution"]:
            print("    تنبيه:", c["caution"])
    if not rep["past_cases"]:
        print(" لا توجد سجلات مطابقة.")

    print("\n-- مستوى الخطر:", rep["risk_level"])
    if rep.get("risk_caveat"):
        print("  !", rep["risk_caveat"])
    for f in rep["risk_factors"]:
        print("  +", f)
    for u in rep["unknown_data"]:
        print("  ? غير معروف:", u)

    print("\n-- التوصية الأولية:", rep["initial_recommendation"])

    print("\n-- مراجعة Team Red --")
    for o in rep["red_team"]:
        print(f" [{o['type']}] {o['title']}\n    {o['detail']}  (المصدر: {o['source']})")

    rv = rep["revised_recommendation"]
    print("\n-- الحل المقترح (بعد اعتراضات Red Team) --")
    print(" ", rv["headline"])
    for n, st in enumerate(rv["steps"], 1):
        print(f"  {n}. [{st['phase']}] {st['action']}\n     السبب: {st['because']}  (المصدر: {st['source']})")
    print(" ", rv["decision_prompt"])

    cf = rep["confidence"]
    print(f"\n-- ثقة الأدلة: {cf['found']}/{cf['total']} ({cf['level']}) | العتبة {cf['threshold']}")
    for it in cf["items"]:
        print("   ", "✔" if it["available"] else "✘", it["label"])

    esc = rep["escalation"]
    if esc["required"]:
        print("\n!! تصعيد مطلوب إلى:", "، ".join(esc["to"]))
        for r in esc["reasons"]:
            print("   -", r)
    else:
        print("\nلا يلزم تصعيد، والقرار النهائي بيد الإنسان.")

    if rep.get("llm_summary"):
        print("\n-- ملخص watsonx --\n", rep["llm_summary"])
    print(f"\n(زمن المسار: {rep['elapsed_seconds']} ث)")
    print("خيارات الإنسان:", " / ".join(rep["human_options"]))


if __name__ == "__main__":
    ticket = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    st = run_case(ticket)
    show(st)
    if st["report"]["status"] == "ready_for_human_review":
        choice = input("\nقرارك (accept/modify/reject/need_info) أو Enter للتخطي: ").strip().lower()
        if choice and choice not in VALID:
            print("قرار غير صالح، لم يُسجَّل شيء. الخيارات:", ", ".join(VALID))
        elif choice:
            note = input("ملاحظة: ")
            tools.log_decision(st["case_id"], choice, note, st["report"]["initial_recommendation"])
            print("تم تسجيل القرار في decisions_log.jsonl")
