"""
Predictor module — loads the trained XGBoost model and runs inference.
"""

import json
import pandas as pd
import joblib

from backend.config import MODEL_PATH, FEATURE_COLUMNS_PATH

# ---------------------------------------------------------------------------
# Load model and feature columns ONCE at module import
# ---------------------------------------------------------------------------
_model = joblib.load(MODEL_PATH)

with open(FEATURE_COLUMNS_PATH, "r") as f:
    FEATURE_COLUMNS = json.load(f)

THRESHOLD = 0.5


def predict(applicant_dict: dict) -> tuple:
    """
    Run prediction on a single applicant.

    Args:
        applicant_dict: dictionary with keys matching FEATURE_COLUMNS.

    Returns:
        (decision, probability_of_default)
        decision: "approved" or "denied"
        probability_of_default: float in [0, 1]
    """
    df = pd.DataFrame([{col: applicant_dict[col] for col in FEATURE_COLUMNS}])
    proba = float(_model.predict_proba(df)[0, 1])
    decision = "denied" if proba >= THRESHOLD else "approved"
    return decision, proba


def get_model():
    """Return the loaded model (used by explainer to create TreeExplainer)."""
    return _model
