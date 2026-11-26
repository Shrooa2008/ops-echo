"""تشغيل العرض:  python main.py "Leak detected on pump P-101 near discharge" """
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
from echo.orchestrator import run_case
from echo import tools

DEFAULT = "Mechanical seal leak detected on pump P-101 near discharge, small drip, vibration slightly higher"


def show(state):
    rep = state["report"]
    print(f"\n=== {state['case_id']}  [{rep.get('data_label', '')}] ===")
    if rep["status"] == "needs_info":
        print(rep["message"], "الحقول الناقصة:", rep["missing_fields"])
        return
    a = rep["asset"]
    print(f"الأصل: {a['asset_id']} ({a['asset_type']}) | {a['location']} | criticality={a['criticality']}")
    print("\n-- حالات سابقة --")
    for c in rep["past_cases"]:
        print(f" [{c['source']}] {c['date']} {c['similarity_note']}: {c['action_taken']} -> {c['outcome']}")
        if c["caution"]:
            print("    تنبيه:", c["caution"])
    if not rep["past_cases"]:
        print(" لا توجد سجلات مطابقة.")
    print("\n-- مستوى الخطر:", rep["risk_level"])
    for f in rep["risk_factors"]:
        print("  +", f)
    for u in rep["unknown_data"]:
        print("  ? غير معروف:", u)
    print("\n-- التوصية الأولية:", rep["initial_recommendation"])
    print("\n-- مراجعة Team Red --")
    for o in rep["red_team"]:
        print(f" [{o['type']}] {o['title']}\n    {o['detail']}  (المصدر: {o['source']})")
    if rep.get("llm_summary"):
        print("\n-- ملخص watsonx --\n", rep["llm_summary"])
    print("\nخيارات الإنسان:", " / ".join(rep["human_options"]))


if __name__ == "__main__":
    ticket = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    st = run_case(ticket)
    show(st)
    if st["report"]["status"] == "ready_for_human_review":
        choice = input("\nقرارك (accept/modify/reject/need_info) أو Enter للتخطي: ").strip()
        if choice:
            note = input("ملاحظة: ")
            tools.log_decision(st["case_id"], choice, note, st["report"]["initial_recommendation"])
            print("تم تسجيل القرار في decisions_log.jsonl")
