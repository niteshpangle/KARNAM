"""
SHAP-based explainer — computes feature contributions and generates
plain-language explanations for loan decisions.
"""

from typing import List

import pandas as pd
import shap

from backend.config import TOP_N_FEATURES, FEATURE_COLUMNS_PATH
from backend.predictor import get_model, FEATURE_COLUMNS
from backend.schemas import FeatureContribution

# ---------------------------------------------------------------------------
# Human-readable feature labels
# ---------------------------------------------------------------------------
FEATURE_LABELS = {
    "RevolvingUtilizationOfUnsecuredLines": "your credit utilization ratio",
    "age": "your age",
    "NumberOfTime30_59DaysPastDueNotWorse": "your history of 30-59 day late payments",
    "DebtRatio": "your debt-to-income ratio",
    "MonthlyIncome": "your monthly income",
    "NumberOfOpenCreditLinesAndLoans": "your number of open credit lines",
    "NumberOfTimes90DaysLate": "your history of 90+ day late payments",
    "NumberRealEstateLoansOrLines": "your real estate loan count",
    "NumberOfTime60_89DaysPastDueNotWorse": "your history of 60-89 day late payments",
    "NumberOfDependents": "your number of dependents",
}

# ---------------------------------------------------------------------------
# SHAP TreeExplainer — loaded ONCE at module import
# ---------------------------------------------------------------------------
_explainer = shap.TreeExplainer(get_model())


def explain(applicant_dict: dict) -> List[FeatureContribution]:
    """
    Compute SHAP values for a single applicant and return the top contributing features.

    Returns a list of FeatureContribution sorted by absolute SHAP value (descending),
    limited to TOP_N_FEATURES items.
    """
    df = pd.DataFrame([{col: applicant_dict[col] for col in FEATURE_COLUMNS}])
    shap_values = _explainer.shap_values(df)

    # shap_values may be a list (one per class) — take class-1 (default/denial)
    if isinstance(shap_values, list):
        sv = shap_values[1][0]
    else:
        sv = shap_values[0]

    # Build list of (feature_name, value, shap_value)
    contributions = []
    for i, col in enumerate(FEATURE_COLUMNS):
        contributions.append(
            FeatureContribution(
                feature_name=col,
                value=float(df.iloc[0][col]),
                shap_value=float(sv[i]),
                direction="increases_risk" if sv[i] > 0 else "decreases_risk",
            )
        )

    # Sort by absolute SHAP value descending, take top N
    contributions.sort(key=lambda c: abs(c.shap_value), reverse=True)
    return contributions[:TOP_N_FEATURES]


def build_plain_language_explanation(
    decision: str, contributions: List[FeatureContribution]
) -> str:
    """
    Generate a template-based plain-language explanation from the SHAP contributions.

    Example output (denied):
        "Your loan application was declined. The main factors were: your credit
         utilization ratio (45% impact, increasing risk), your history of 90+ day
         late payments (32% impact, increasing risk), and your debt-to-income ratio
         (23% impact, increasing risk)."

    Example output (approved):
        "Your loan application was approved. The main positive factors were: your
         monthly income, your age, and your credit utilization ratio."
    """
    # Compute percentage impact for each feature
    total_abs = sum(abs(c.shap_value) for c in contributions)
    if total_abs == 0:
        total_abs = 1  # avoid division by zero

    parts = []
    for c in contributions:
        label = FEATURE_LABELS.get(c.feature_name, c.feature_name)
        pct = round(abs(c.shap_value) / total_abs * 100)
        direction_text = "increasing risk" if c.direction == "increases_risk" else "decreasing risk"
        parts.append(f"{label} ({pct}% impact, {direction_text})")

    if decision == "denied":
        intro = "Your loan application was declined."
        if len(parts) == 1:
            factors = parts[0]
        elif len(parts) == 2:
            factors = f"{parts[0]} and {parts[1]}"
        else:
            factors = ", ".join(parts[:-1]) + f", and {parts[-1]}"
        return f"{intro} The main factors were: {factors}."
    else:
        intro = "Your loan application was approved."
        # For approved, list factors without percentages for friendlier tone
        friendly_parts = []
        for c in contributions:
            label = FEATURE_LABELS.get(c.feature_name, c.feature_name)
            friendly_parts.append(label)

        if len(friendly_parts) == 1:
            factors = friendly_parts[0]
        elif len(friendly_parts) == 2:
            factors = f"{friendly_parts[0]} and {friendly_parts[1]}"
        else:
            factors = ", ".join(friendly_parts[:-1]) + f", and {friendly_parts[-1]}"
        return f"{intro} The main positive factors were: {factors}."
