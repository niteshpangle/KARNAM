"""
Tests for the FastAPI application endpoints.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tempfile
from fastapi.testclient import TestClient
import backend.audit_log as audit_log_module

# Use temp DB for test isolation
_tmpdir = tempfile.mkdtemp()
audit_log_module.AUDIT_DB_PATH = os.path.join(_tmpdir, "test_api_audit.db")

from backend.main import app

client = TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_200(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "model_version" in data


class TestPredictEndpoint:
    def _valid_payload(self):
        return {
            "applicant": {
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
            "language": "hi",
        }

    def test_predict_returns_200(self):
        response = client.post("/predict", json=self._valid_payload())
        assert response.status_code == 200

    def test_predict_response_schema(self):
        response = client.post("/predict", json=self._valid_payload())
        data = response.json()
        assert "decision" in data
        assert data["decision"] in ("approved", "denied")
        assert "probability_of_default" in data
        assert isinstance(data["probability_of_default"], float)
        assert "top_features" in data
        assert isinstance(data["top_features"], list)
        assert "explanation_en" in data
        assert "explanation_translated" in data
        assert "language" in data
        assert "model_version" in data
        assert "timestamp" in data
        assert "record_id" in data

    def test_predict_with_default_payload(self):
        """POST with minimal body (all defaults) should still work."""
        response = client.post("/predict", json={})
        assert response.status_code == 200

    def test_predict_high_risk(self):
        """High-risk applicant should be denied."""
        payload = {
            "applicant": {
                "RevolvingUtilizationOfUnsecuredLines": 1.5,
                "age": 25,
                "NumberOfTime30_59DaysPastDueNotWorse": 8,
                "DebtRatio": 3.0,
                "MonthlyIncome": 1500.0,
                "NumberOfOpenCreditLinesAndLoans": 15,
                "NumberOfTimes90DaysLate": 5,
                "NumberRealEstateLoansOrLines": 0,
                "NumberOfTime60_89DaysPastDueNotWorse": 4,
                "NumberOfDependents": 4.0,
            },
            "language": "en",
        }
        response = client.post("/predict", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["decision"] == "denied"


class TestAuditLogEndpoint:
    def test_audit_log_returns_list(self):
        response = client.get("/audit-log")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_audit_log_reflects_predictions(self):
        """After a prediction, the audit log should contain that record."""
        # Make a prediction first
        payload = {
            "applicant": {
                "RevolvingUtilizationOfUnsecuredLines": 0.02,
                "age": 60,
                "NumberOfTime30_59DaysPastDueNotWorse": 0,
                "DebtRatio": 0.05,
                "MonthlyIncome": 15000.0,
                "NumberOfOpenCreditLinesAndLoans": 3,
                "NumberOfTimes90DaysLate": 0,
                "NumberRealEstateLoansOrLines": 2,
                "NumberOfTime60_89DaysPastDueNotWorse": 0,
                "NumberOfDependents": 0.0,
            },
            "language": "en",
        }
        pred_response = client.post("/predict", json=payload)
        record_id = pred_response.json()["record_id"]

        # Check audit log
        log_response = client.get("/audit-log")
        records = log_response.json()
        record_ids = [r["record_id"] for r in records]
        assert record_id in record_ids
