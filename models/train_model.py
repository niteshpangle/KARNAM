"""
Train XGBoost classifier on the "Give Me Some Credit" dataset.

Produces:
    models/model.pkl           — trained XGBClassifier
    models/feature_columns.json — ordered feature list

Usage:
    python models/train_model.py
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score
from xgboost import XGBClassifier
import joblib

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
DATA_PATH = os.path.join(PROJECT_ROOT, "data", "raw", "cs-training.csv")
MODEL_PATH = os.path.join(SCRIPT_DIR, "model.pkl")
FEATURES_PATH = os.path.join(SCRIPT_DIR, "feature_columns.json")

# ---------------------------------------------------------------------------
# Feature columns (exact names used throughout the codebase)
# ---------------------------------------------------------------------------
FEATURE_COLUMNS = [
    "RevolvingUtilizationOfUnsecuredLines",
    "age",
    "NumberOfTime30_59DaysPastDueNotWorse",
    "DebtRatio",
    "MonthlyIncome",
    "NumberOfOpenCreditLinesAndLoans",
    "NumberOfTimes90DaysLate",
    "NumberRealEstateLoansOrLines",
    "NumberOfTime60_89DaysPastDueNotWorse",
    "NumberOfDependents",
]

TARGET_COLUMN = "SeriousDlqin2yrs"


def generate_synthetic_data(n_samples: int = 150_000) -> pd.DataFrame:
    """Generate synthetic credit data as a fallback when Kaggle CSV is unavailable."""
    print("[INFO] Kaggle dataset not found. Generating synthetic fallback data...")
    rng = np.random.RandomState(42)

    data = pd.DataFrame({
        "RevolvingUtilizationOfUnsecuredLines": rng.exponential(0.3, n_samples).clip(0, 2),
        "age":                                  rng.normal(52, 15, n_samples).clip(21, 100).astype(int),
        "NumberOfTime30_59DaysPastDueNotWorse":  rng.poisson(0.4, n_samples).clip(0, 15),
        "DebtRatio":                             rng.exponential(0.5, n_samples).clip(0, 5),
        "MonthlyIncome":                         rng.lognormal(8.5, 0.8, n_samples).clip(0, 50000),
        "NumberOfOpenCreditLinesAndLoans":        rng.poisson(8, n_samples).clip(0, 50),
        "NumberOfTimes90DaysLate":                rng.poisson(0.1, n_samples).clip(0, 15),
        "NumberRealEstateLoansOrLines":           rng.poisson(1, n_samples).clip(0, 10),
        "NumberOfTime60_89DaysPastDueNotWorse":   rng.poisson(0.1, n_samples).clip(0, 10),
        "NumberOfDependents":                     rng.poisson(0.8, n_samples).astype(float),
    })

    # Introduce ~5% missing values in MonthlyIncome and NumberOfDependents
    mi_mask = rng.rand(n_samples) < 0.05
    nd_mask = rng.rand(n_samples) < 0.05
    data.loc[mi_mask, "MonthlyIncome"] = np.nan
    data.loc[nd_mask, "NumberOfDependents"] = np.nan

    # Generate target: higher risk for high utilization, late payments, high debt ratio
    # Use stronger coefficients and a higher intercept to get ~7% default rate (realistic)
    risk_score = (
        2.0 * data["RevolvingUtilizationOfUnsecuredLines"].fillna(0)
        + 1.5 * data["NumberOfTimes90DaysLate"].fillna(0)
        + 0.8 * data["NumberOfTime30_59DaysPastDueNotWorse"].fillna(0)
        + 1.0 * data["NumberOfTime60_89DaysPastDueNotWorse"].fillna(0)
        + 0.5 * data["DebtRatio"].fillna(0)
        - 0.05 * data["MonthlyIncome"].fillna(5000) / 1000
        - 0.03 * data["age"].fillna(50)
    )
    # Shift intercept to target ~7% positive rate
    prob = 1 / (1 + np.exp(-(risk_score - 3.0)))
    data[TARGET_COLUMN] = (rng.rand(n_samples) < prob).astype(int)

    # Save so subsequent runs can reuse
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    data.to_csv(DATA_PATH, index=False)
    print(f"[INFO] Synthetic data saved to {DATA_PATH} ({len(data)} rows)")
    return data


def load_data() -> pd.DataFrame:
    """Load dataset from CSV or generate synthetic fallback."""
    if os.path.exists(DATA_PATH):
        print(f"[INFO] Loading dataset from {DATA_PATH}")
        df = pd.read_csv(DATA_PATH)
        # Kaggle CSV has an unnamed index column; drop it if present
        if "Unnamed: 0" in df.columns:
            df = df.drop(columns=["Unnamed: 0"])
        return df
    else:
        return generate_synthetic_data()


def preprocess(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Handle missing values and return features + target."""
    df = df.copy()

    # Median-impute MonthlyIncome and NumberOfDependents
    df["MonthlyIncome"] = df["MonthlyIncome"].fillna(df["MonthlyIncome"].median())
    df["NumberOfDependents"] = df["NumberOfDependents"].fillna(df["NumberOfDependents"].median())

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]
    return X, y


def train():
    """Train the XGBoost model and save artifacts."""
    print("=" * 60)
    print("XAI Audit Platform — Model Training")
    print("=" * 60)

    # Load & preprocess
    df = load_data()
    print(f"[INFO] Dataset shape: {df.shape}")
    X, y = preprocess(df)
    print(f"[INFO] Target distribution:\n{y.value_counts().to_string()}")

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"[INFO] Train: {len(X_train)}, Test: {len(X_test)}")

    # Train
    print("[INFO] Training XGBClassifier...")
    model = XGBClassifier(
        n_estimators=200,
        max_depth=4,
        use_label_encoder=False,
        eval_metric="logloss",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train, verbose=False)

    # Evaluate
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    acc = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)
    auc = roc_auc_score(y_test, y_proba)

    print(f"\n{'Metric':<20} {'Value':<10}")
    print("-" * 30)
    print(f"{'Accuracy':<20} {acc:.4f}")
    print(f"{'Precision':<20} {prec:.4f}")
    print(f"{'Recall':<20} {rec:.4f}")
    print(f"{'ROC-AUC':<20} {auc:.4f}")

    if acc < 0.80:
        print("\n[WARNING] Accuracy below 0.80 — model may need tuning.")
    else:
        print(f"\n[OK] Accuracy {acc:.4f} meets the > 0.80 threshold.")

    # Save artifacts
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"[INFO] Model saved to {MODEL_PATH}")

    with open(FEATURES_PATH, "w") as f:
        json.dump(FEATURE_COLUMNS, f, indent=2)
    print(f"[INFO] Feature columns saved to {FEATURES_PATH}")

    print("\n[DONE] Training complete.")
    return model


if __name__ == "__main__":
    train()
