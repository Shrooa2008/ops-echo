"""اختبارات تطابق جدول معايير القبول (القسم 7 في الوثيقة).  python -m unittest"""
import unittest
from echo.orchestrator import run_case


class Acceptance(unittest.TestCase):
    def test_asset_with_history(self):
        r = run_case("Seal leak on pump P-101")["report"]
        self.assertTrue(r["past_cases"])
        self.assertTrue(all(c["source"] for c in r["past_cases"]))

    def test_asset_without_history_no_invention(self):
        r = run_case("Vibration on compressor C-201")["report"]
        self.assertEqual(r["past_cases"], [])
        self.assertTrue(any("لا توجد سجلات" in o["title"] for o in r["red_team"]))

    def test_missing_contract_no_invented_expiry(self):
        r = run_case("Seal leak on pump P-102")["report"]
        self.assertTrue(any("العقد" in u for u in r["unknown_data"]))

    def test_safety_sop_cited(self):
        r = run_case("Seal leak on pump P-101")["report"]
        self.assertTrue(any(s["id"] == "SOP-PUMP-07" for s in r["sops"]))

    def test_red_team_flags_assumption(self):
        r = run_case("Seal leak on pump P-101")["report"]
        self.assertTrue(any(o["type"] == "needs_verification" for o in r["red_team"]))

    def test_different_outcomes_shown(self):
        r = run_case("Seal leak on pump P-101")["report"]
        outs = {c["outcome"] for c in r["past_cases"]}
        self.assertGreater(len(outs), 1)

    def test_incomplete_ticket(self):
        r = run_case("something is wrong")["report"]
        self.assertEqual(r["status"], "needs_info")


if __name__ == "__main__":
    unittest.main()
