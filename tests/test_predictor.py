"""
Tests for backend.predictor — model loading and prediction logic.
"""

import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.predictor import predict, FEATURE_COLUMNS


def _make_applicant(**overrides) -> dict:
    """Create a default low-risk applicant dict, with optional overrides."""
    defaults = {
        "RevolvingUtilizationOfUnsecuredLines": 0.05,
        "age": 55,
        "NumberOfTime30_59DaysPastDueNotWorse": 0,
        "DebtRatio": 0.1,
        "MonthlyIncome": 10000.0,
        "NumberOfOpenCreditLinesAndLoans": 5,
        "NumberOfTimes90DaysLate": 0,
        "NumberRealEstateLoansOrLines": 1,
        "NumberOfTime60_89DaysPastDueNotWorse": 0,
        "NumberOfDependents": 1.0,
    }
    defaults.update(overrides)
    return defaults


class TestPredictor:
    """Tests for the predict() function."""

    def test_low_risk_applicant_approved(self):
        """A very low-risk applicant should be approved."""
        applicant = _make_applicant(
            RevolvingUtilizationOfUnsecuredLines=0.02,
            age=55,
            NumberOfTime30_59DaysPastDueNotWorse=0,
            DebtRatio=0.05,
            MonthlyIncome=12000.0,
            NumberOfTimes90DaysLate=0,
            NumberOfTime60_89DaysPastDueNotWorse=0,
        )
        decision, proba = predict(applicant)
        assert decision == "approved", f"Expected 'approved', got '{decision}' (p={proba})"
        assert 0.0 <= proba < 0.5

    def test_high_risk_applicant_denied(self):
        """A clearly high-risk applicant should be denied."""
        applicant = _make_applicant(
            RevolvingUtilizationOfUnsecuredLines=1.5,
            age=25,
            NumberOfTime30_59DaysPastDueNotWorse=8,
            DebtRatio=3.0,
            MonthlyIncome=1500.0,
            NumberOfTimes90DaysLate=5,
            NumberOfTime60_89DaysPastDueNotWorse=4,
            NumberOfDependents=4.0,
        )
        decision, proba = predict(applicant)
        assert decision == "denied", f"Expected 'denied', got '{decision}' (p={proba})"
        assert 0.5 <= proba <= 1.0

    def test_prediction_returns_valid_types(self):
        """predict() must return (str, float)."""
        applicant = _make_applicant()
        decision, proba = predict(applicant)
        assert isinstance(decision, str)
        assert isinstance(proba, float)
        assert decision in ("approved", "denied")
        assert 0.0 <= proba <= 1.0

    def test_feature_columns_loaded(self):
        """Feature columns list should have exactly 10 items."""
        assert len(FEATURE_COLUMNS) == 10
