"""
Tests for backend.audit_log — append-only SQLite audit logger.
"""

import sys
import os
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import backend.audit_log as audit_log_module
from backend.audit_log import write_record, read_all_records


class TestAuditLog:
    """Tests for the audit log module."""

    def setup_method(self):
        """Use a temporary database for each test."""
        self._orig_path = audit_log_module.AUDIT_DB_PATH
        self._tmpdir = tempfile.mkdtemp()
        audit_log_module.AUDIT_DB_PATH = os.path.join(self._tmpdir, "test_audit.db")

    def teardown_method(self):
        """Restore original DB path."""
        test_db = audit_log_module.AUDIT_DB_PATH
        audit_log_module.AUDIT_DB_PATH = self._orig_path
        # Clean up temp db
        if os.path.exists(test_db):
            os.remove(test_db)

    def _sample_record(self) -> dict:
        return {
            "applicant_input": {
                "RevolvingUtilizationOfUnsecuredLines": 0.5,
                "age": 45,
                "NumberOfTime30_59DaysPastDueNotWorse": 0,
                "DebtRatio": 0.3,
                "MonthlyIncome": 5000.0,
                "NumberOfOpenCreditLinesAndLoans": 8,
                "NumberOfTimes90DaysLate": 0,
                "NumberRealEstateLoansOrLines": 1,
                "NumberOfTime60_89DaysPastDueNotWorse": 0,
                "NumberOfDependents": 1.0,
            },
            "decision": "approved",
            "probability_of_default": 0.15,
            "top_features": [
                {"feature_name": "age", "value": 45, "shap_value": -0.1, "direction": "decreases_risk"}
            ],
            "explanation_en": "Your loan application was approved.",
            "explanation_translated": "आपका ऋण आवेदन स्वीकृत हो गया है।",
            "language": "hi",
            "model_version": "v1.0-test",
        }

    def test_write_and_read_record(self):
        """Write a record, read it back, and verify all fields match."""
        record = self._sample_record()
        record_id, timestamp = write_record(record)

        assert isinstance(record_id, str)
        assert len(record_id) > 0

        records = read_all_records()
        assert len(records) == 1

        r = records[0]
        assert r["record_id"] == record_id
        assert r["decision"] == record["decision"]
        assert r["probability_of_default"] == record["probability_of_default"]
        assert r["explanation_en"] == record["explanation_en"]
        assert r["explanation_translated"] == record["explanation_translated"]
        assert r["language"] == record["language"]
        assert r["model_version"] == record["model_version"]
        assert r["applicant_input"]["age"] == 45

    def test_multiple_records_ordered_by_timestamp(self):
        """Multiple records should be returned newest-first."""
        import time

        r1 = self._sample_record()
        r1["decision"] = "approved"
        write_record(r1)

        time.sleep(0.01)  # ensure distinct timestamps

        r2 = self._sample_record()
        r2["decision"] = "denied"
        write_record(r2)

        records = read_all_records()
        assert len(records) == 2
        assert records[0]["decision"] == "denied"   # newest first
        assert records[1]["decision"] == "approved"

    def test_no_update_or_delete_in_public_api(self):
        """The module should NOT expose any update or delete functions."""
        public_names = [
            name for name in dir(audit_log_module)
            if not name.startswith("_")
        ]
        for name in public_names:
            lower_name = name.lower()
            assert "update" not in lower_name, f"Found update function: {name}"
            assert "delete" not in lower_name, f"Found delete function: {name}"
            assert "drop" not in lower_name, f"Found drop function: {name}"
            assert "remove" not in lower_name, f"Found remove function: {name}"

    def test_empty_log_returns_empty_list(self):
        """Reading from an empty log should return an empty list."""
        records = read_all_records()
        assert records == []
