"""
تقييم الذكاء بمجموعة ذهبية (10 حالات). يقيس معايير نجاح MVP:
  1) صحة الإجابة      الهدف: 8 من 10
  2) الاستشهاد بالمصدر الهدف: كل معلومة بمصدر (أو وسم 'insufficient evidence')
  3) التصعيد الصحيح   الهدف: 9 من 10 (للحالات التي يجب أن تُصعَّد)
  4) زمن المسار       الهدف: أقل من دقيقتين
التشغيل:  python eval/run_eval.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from echo.orchestrator import run_case  # noqa: E402


def check(rep, exp):
    """يرجع قائمة الإخفاقات (فارغة = نجاح)."""
    fails = []
    if rep["status"] != exp["status"]:
        return [f"status={rep['status']} متوقع {exp['status']}"]
    if exp.get("asset") and (rep.get("asset") or {}).get("asset_id") != exp["asset"]:
        fails.append("asset")
    cases = rep.get("past_cases", [])
    if "min_cases" in exp and len(cases) < exp["min_cases"]:
        fails.append("min_cases")
    if "max_cases" in exp and len(cases) > exp["max_cases"]:
        fails.append("max_cases")
    for cid in exp.get("case_ids", []):
        if cid not in [c["incident_id"] for c in cases]:
            fails.append(f"case {cid}")
    if "max_objections" in exp and len(rep.get("red_team", [])) > exp["max_objections"]:
        fails.append("objections")
    if exp.get("risk") and rep.get("risk_level") != exp["risk"]:
        fails.append("risk")
    if exp.get("sop") and exp["sop"] not in [s["id"] for s in rep.get("sops", [])]:
        fails.append("sop")
    if exp.get("objection_contains") and not any(exp["objection_contains"] in o["title"] for o in rep.get("red_team", [])):
        fails.append("objection")
    if exp.get("unknown_contains") and not any(exp["unknown_contains"] in u for u in rep.get("unknown_data", [])):
        fails.append("unknown_data")
    if exp.get("caution_case") and not any(c["incident_id"] == exp["caution_case"] and c["caution"] for c in cases):
        fails.append("caution")
    if "revised_min_steps" in exp and len(rep.get("revised_recommendation", {}).get("steps", [])) < exp["revised_min_steps"]:
        fails.append("revised_steps")
    if exp.get("missing_contains") and exp["missing_contains"] not in rep.get("missing_fields", []):
        fails.append("missing_fields")
    return fails


def cited(rep):
    """هل كل معلومة معروضة لها مصدر؟"""
    if rep["status"] != "ready_for_human_review":
        return True  # لا معلومات تُعرض
    ok = all(c.get("source") for c in rep["past_cases"])
    ok &= all(s.get("source") for s in rep["sops"])
    ok &= all(o.get("source") for o in rep["red_team"])  # إما مصدر أو insufficient evidence
    ok &= all(st.get("source") for st in rep["revised_recommendation"]["steps"])
    return bool(ok)


def main():
    golden = json.loads((ROOT / "eval" / "golden_set.json").read_text(encoding="utf-8"))
    rows, correct, cite_ok, esc_ok, esc_total, max_t = [], 0, 0, 0, 0, 0.0
    for g in golden:
        rep = run_case(g["ticket"])["report"]
        fails = check(rep, g["expect"])
        c, ci = not fails, cited(rep)
        correct += c
        cite_ok += ci
        esc_total += 1  # التصعيد المتوقع (نعم/لا) يجب أن يطابق السلوك، فلا نصعّد زيادة ولا نقصاً
        esc_ok += bool(rep["escalation"]["required"]) == bool(g["expect"].get("escalation"))
        max_t = max(max_t, rep["elapsed_seconds"])
        rows.append((g["id"], g["type"], rep["status"], "✔" if c else "✘ " + "،".join(fails),
                     "✔" if ci else "✘", rep["elapsed_seconds"]))

    n = len(golden)
    lines = ["| الحالة | النوع | الحالة الناتجة | الصحة | المصدر | الزمن (ث) |", "|---|---|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in rows]
    summary = [
        "",
        "| المعيار | الهدف | النتيجة | الحكم |",
        "|---|---|---|---|",
        f"| صحة الإجابة | 8 من 10 | {correct} من {n} | {'نجاح' if correct >= 8 else 'فشل'} |",
        f"| الاستشهاد بالمصدر | كل إجابة بمصدر | {cite_ok} من {n} | {'نجاح' if cite_ok == n else 'فشل'} |",
        f"| التصعيد الصحيح | 9 من 10 | {esc_ok} من {esc_total} | {'نجاح' if esc_ok >= 9 else 'فشل'} |",
        f"| زمن المسار الكامل | أقل من دقيقتين | أقصى زمن {max_t} ث | {'نجاح' if max_t < 120 else 'فشل'} |",
    ]
    out = "\n".join(lines + summary)
    print(out)
    (ROOT / "docs" / "eval_results.md").write_text(
        "# نتائج التقييم (بيانات تجريبية - Data Demo)\n\n"
        "قياس على مجموعة ذهبية من 10 حالات اصطناعية. النتائج لا تُعمَّم على بيانات حقيقية.\n\n" + out + "\n",
        encoding="utf-8")
    return 0 if (correct >= 8 and cite_ok == n and esc_ok >= 9 and max_t < 120) else 1


if __name__ == "__main__":
    sys.exit(main())
