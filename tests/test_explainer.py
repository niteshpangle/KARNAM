"""
Tests for backend.explainer — SHAP explanation generation.
"""

import sys
import os
import re

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import TOP_N_FEATURES
from backend.explainer import explain, build_plain_language_explanation


def _make_applicant(**overrides) -> dict:
    """Create a default applicant dict with optional overrides."""
    defaults = {
        "RevolvingUtilizationOfUnsecuredLines": 0.5,
        "age": 45,
        "NumberOfTime30_59DaysPastDueNotWorse": 2,
        "DebtRatio": 0.8,
        "MonthlyIncome": 5000.0,
        "NumberOfOpenCreditLinesAndLoans": 8,
        "NumberOfTimes90DaysLate": 1,
        "NumberRealEstateLoansOrLines": 1,
        "NumberOfTime60_89DaysPastDueNotWorse": 0,
        "NumberOfDependents": 2.0,
    }
    defaults.update(overrides)
    return defaults


class TestExplainer:
    """Tests for explain() and build_plain_language_explanation()."""

    def test_explain_returns_correct_count(self):
        """explain() should return exactly TOP_N_FEATURES items."""
        applicant = _make_applicant()
        contributions = explain(applicant)
        assert len(contributions) == TOP_N_FEATURES

    def test_explain_sorted_by_absolute_shap_value(self):
        """Contributions should be sorted by |shap_value| descending."""
        applicant = _make_applicant()
        contributions = explain(applicant)
        abs_values = [abs(c.shap_value) for c in contributions]
        assert abs_values == sorted(abs_values, reverse=True)

    def test_explain_valid_directions(self):
        """Each contribution should have a valid direction."""
        applicant = _make_applicant()
        contributions = explain(applicant)
        for c in contributions:
            assert c.direction in ("increases_risk", "decreases_risk")

    def test_plain_language_no_unfilled_braces_denied(self):
        """Denied explanation should have no unfilled template braces."""
        applicant = _make_applicant(
            NumberOfTimes90DaysLate=5,
            RevolvingUtilizationOfUnsecuredLines=1.5,
        )
        contributions = explain(applicant)
        text = build_plain_language_explanation("denied", contributions)
        assert "{" not in text and "}" not in text, f"Unfilled braces in: {text}"
        assert len(text) > 20, "Explanation too short"

    def test_plain_language_no_unfilled_braces_approved(self):
        """Approved explanation should have no unfilled template braces."""
        applicant = _make_applicant(
            RevolvingUtilizationOfUnsecuredLines=0.02,
            NumberOfTimes90DaysLate=0,
        )
        contributions = explain(applicant)
        text = build_plain_language_explanation("approved", contributions)
        assert "{" not in text and "}" not in text, f"Unfilled braces in: {text}"
        assert len(text) > 20, "Explanation too short"

    def test_plain_language_contains_feature_names(self):
        """Explanation should reference human-readable feature names."""
        applicant = _make_applicant()
        contributions = explain(applicant)
        text = build_plain_language_explanation("denied", contributions)
        # Should contain at least one human-readable label (not raw feature name)
        readable_fragments = [
            "credit utilization", "age", "late payments", "debt-to-income",
            "monthly income", "credit lines", "dependents", "real estate",
        ]
        found = any(frag in text.lower() for frag in readable_fragments)
        assert found, f"No human-readable feature names found in: {text}"

    def test_percentages_sum_to_100_or_less(self):
        """Impact percentages in the explanation should sum to <= 100."""
        applicant = _make_applicant()
        contributions = explain(applicant)
        text = build_plain_language_explanation("denied", contributions)
        # Extract percentages like "45% impact"
        pcts = re.findall(r"(\d+)% impact", text)
        if pcts:
            total = sum(int(p) for p in pcts)
            assert total <= 100, f"Percentages sum to {total} > 100 in: {text}"
