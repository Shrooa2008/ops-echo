"""
Run the demo:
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
        print(f"Status: {rep['status']}")
        print(rep["message"])
        if rep.get("missing_fields"):
            print("Missing fields:", ", ".join(rep["missing_fields"]))
        esc = rep["escalation"]
        print("Escalate to:", ", ".join(esc["to"]), "| Reason:", ", ".join(esc["reasons"]))
        return

    a = rep["asset"]
    print(f"Asset: {a['asset_id']} ({a['asset_type']}) | {a['location']} | criticality={a['criticality']}")
    print(f"(Reference date for demo data: {rep['reference_date']})")

    print("\n-- Past incidents --")
    for c in rep["past_cases"]:
        print(f" [{c['source']}] {c['date']} {c['similarity_note']}: {c['action_taken']} -> {c['outcome']}")
        if c["caution"]:
            print("    Caution:", c["caution"])
    if not rep["past_cases"]:
        print(" No matching records found.")

    print("\n-- Risk level:", rep["risk_level"])
    for f in rep["risk_factors"]:
        print("  +", f)
    for u in rep["unknown_data"]:
        print("  ? Unknown:", u)

    print("\n-- Initial recommendation:", rep["initial_recommendation"])

    print("\n-- Red Team review --")
    for o in rep["red_team"]:
        print(f" [{o['type']}] {o['title']}\n    {o['detail']}  (Source: {o['source']})")

    cf = rep["confidence"]
    print(f"\n-- Evidence confidence: {cf['found']}/{cf['total']} ({cf['level']}) | Threshold {cf['threshold']}")
    for it in cf["items"]:
        print("   ", "✔" if it["available"] else "✘", it["label"])

    esc = rep["escalation"]
    if esc["required"]:
        print("\n!! Escalation required — to:", ", ".join(esc["to"]))
        for r in esc["reasons"]:
            print("   -", r)
    else:
        print("\nNo escalation required. Final decision rests with the human.")

    if rep.get("llm_summary"):
        print("\n-- watsonx summary --\n", rep["llm_summary"])
    print(f"\n(Pipeline elapsed: {rep['elapsed_seconds']} s)")
    print("Human options:", " / ".join(rep["human_options"]))


if __name__ == "__main__":
    ticket = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    st = run_case(ticket)
    show(st)
    if st["report"]["status"] == "ready_for_human_review":
        choice = input("\nYour decision (accept/modify/reject/need_info) or Enter to skip: ").strip().lower()
        if choice and choice not in VALID:
            print("Invalid decision — nothing recorded. Valid options:", ", ".join(VALID))
        elif choice:
            note = input("Note: ")
            tools.log_decision(st["case_id"], choice, note, st["report"]["initial_recommendation"])
            print("Decision recorded in decisions_log.jsonl")
