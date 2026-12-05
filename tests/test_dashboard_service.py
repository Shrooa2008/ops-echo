"""
Unit tests for services/dashboard.py.
Run: python -m unittest tests/test_dashboard_service.py -v
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services import dashboard


class DashboardServiceTests(unittest.TestCase):
    def test_load_decisions_handles_missing_and_malformed_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "decisions_log.jsonl"
            log_path.write_text(
                json.dumps({"case_id": "CASE-1", "decision": "accept", "note": "ok", "recommendation": "Replace"}) + "\n"
                + "{corrupt json line\n\n"
                + json.dumps({"case_id": "CASE-2", "decision": "modify", "note": "check alignment", "recommendation": "Inspect"}) + "\n",
                encoding="utf-8",
            )
            with patch.object(dashboard, "LOG_FILE", log_path):
                rows = dashboard.load_decisions_log()
                self.assertEqual(len(rows), 2)
                # Newest first
                self.assertEqual(rows[0]["case_id"], "CASE-2")
                self.assertEqual(rows[1]["case_id"], "CASE-1")

    def test_filter_decisions(self):
        sample = [
            {"case_id": "CASE-A1", "decision": "accept", "note": "approved", "recommendation": "Replace seal"},
            {"case_id": "CASE-B2", "decision": "reject", "note": "out of stock", "recommendation": "Replace seal"},
        ]
        self.assertEqual(len(dashboard.filter_decisions(sample, decision_filter="reject")), 1)
        self.assertEqual(len(dashboard.filter_decisions(sample, search_query="CASE-A1")), 1)
        self.assertEqual(len(dashboard.filter_decisions(sample, search_query="stock", decision_filter="reject")), 1)
        self.assertEqual(len(dashboard.filter_decisions(sample, search_query="stock", decision_filter="accept")), 0)

    def test_get_dashboard_metrics_counts_accurately(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "assets.csv").write_text(
                "asset_id,asset_type,location,criticality,status,fluid_type,hydrocarbon\n"
                "P-101,pump,Unit A,High,Running,Crude oil,yes\n"
                "P-103,pump,Utility,Medium,Running,Water,no\n",
                encoding="utf-8",
            )
            (tmp_path / "maintenance_history.csv").write_text(
                "incident_id,asset_id,date,description,action_taken,outcome,evidence_ref\n"
                "INC-001,P-101,2025-03-12,Leak,Replaced,Recurred,WO-1\n",
                encoding="utf-8",
            )
            (tmp_path / "sops.csv").write_text(
                "document_id,title,version,section,text,source,applies_to,hse_if_hydrocarbon\n"
                "SOP-1,Pump,v1,1,Text,SOP-1 s1,pump,yes\n",
                encoding="utf-8",
            )
            log_path = tmp_path / "decisions_log.jsonl"
            log_path.write_text(
                json.dumps({"case_id": "CASE-1", "decision": "accept"}) + "\n",
                encoding="utf-8",
            )
            session_cases = [
                {"case_id": "CASE-1", "status": "ready_for_human_review", "risk_level": "High", "decision_logged": True},
                {"case_id": "CASE-2", "status": "ready_for_human_review", "risk_level": "Medium", "decision_logged": False},
                {"case_id": "CASE-3", "status": "needs_info"},
            ]
            with patch.object(dashboard, "DATA_DIR", tmp_path), patch.object(dashboard, "LOG_FILE", log_path):
                m = dashboard.get_dashboard_metrics(session_cases)
                self.assertEqual(m["total_assets"], 2)
                self.assertEqual(m["high_criticality_assets"], 1)
                self.assertEqual(m["total_historical_incidents"], 1)
                self.assertEqual(m["session_analyzed_count"], 3)
                self.assertEqual(m["high_risk_cases_count"], 1)
                self.assertEqual(m["pending_decisions_count"], 1)
                self.assertEqual(m["insufficient_or_blocked_count"], 1)
                self.assertEqual(m["logged_decisions_count"], 1)


if __name__ == "__main__":
    unittest.main()
