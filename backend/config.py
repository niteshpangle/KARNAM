"""
Configuration constants for the XAI Audit Platform backend.
"""

import os

# Resolve paths relative to the project root (one level up from backend/)
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)

MODEL_PATH = os.path.join(_PROJECT_ROOT, "models", "model.pkl")
FEATURE_COLUMNS_PATH = os.path.join(_PROJECT_ROOT, "models", "feature_columns.json")
AUDIT_DB_PATH = os.path.join(_PROJECT_ROOT, "audit_store", "audit_log.db")

SUPPORTED_LANGUAGES = {"en": "english", "hi": "hindi", "mr": "marathi"}
MODEL_VERSION = "v1.0-xgboost-giveme-some-credit"
TOP_N_FEATURES = 3
