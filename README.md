# KARNAAM - XAI Audit Platform

**Explainable AI for Fair Lending — RBI-compliant audit trail for loan decisions**

A platform that predicts loan approval/denial using XGBoost, provides SHAP-based plain-language explanations in multiple languages (English, Hindi, Marathi), and logs every decision to an immutable audit trail.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- pip

### 1. Setup Environment

```bash
# Clone and enter the project
cd xai-audit-platform

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Train the Model

```bash
python models/train_model.py
```

This will:
- Load the Kaggle dataset from `data/raw/cs-training.csv` OR generate synthetic fallback data
- Train an XGBoost classifier
- Save `models/model.pkl` and `models/feature_columns.json`
- Print accuracy metrics (expected > 0.80)

### 3. Start the Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

Verify it's running:
```bash
curl http://localhost:8000/health
# → {"status":"ok","model_version":"v1.0-xgboost-giveme-some-credit"}
```

### 4. Start the Frontend

In a **new terminal** (with venv activated):

```bash
streamlit run frontend/app.py --server.port 8501
```

### 5. Open the App

Navigate to **http://localhost:8501** in your browser.

The Streamlit app requires authentication before making predictions. Use the
default demo account `admin` / `admin123`, or select **Create account** on the
login screen to register a normal customer account. Customer accounts can run
predictions and view their own audit history; admin and auditor accounts can
view the complete audit log. The same registration flow is also available via
`POST /signup`.

---

## 📡 Port Numbers

| Service  | Port |
|----------|------|
| Backend (FastAPI) | `8000` |
| Frontend (Streamlit) | `8501` |

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

All 28 tests should pass.

---

## 🏗️ Architecture

```
Streamlit UI  ──►  FastAPI Backend  ──►  XGBoost Model
                        │
              ┌─────────┼──────────┐
              ▼         ▼          ▼
        SHAP Explainer  Translator  SQLite Audit Log
```

**Data flow for one request:**
1. UI sends applicant features to `POST /predict`
2. Backend runs XGBoost model → prediction + probability
3. Backend runs SHAP TreeExplainer → top contributing features
4. Backend generates template-based plain-English explanation
5. Backend translates explanation to Hindi/Marathi (online or offline fallback)
6. Backend writes full record to append-only SQLite audit log
7. Backend returns JSON response to UI
8. UI renders: decision badge, explanation, SHAP chart

---

## 🔧 Troubleshooting

### Translation API fails at venue (no internet)

**This is handled automatically.** The system has a built-in offline fallback in `backend/translations_fallback.json` with pre-translated template sentences in Hindi and Marathi. When the Google Translate API call fails, the system seamlessly switches to the fallback — no action needed.

### Model file not found

Run `python models/train_model.py` to generate `model.pkl` and `feature_columns.json`.

### Kaggle dataset unavailable

The training script automatically generates synthetic fallback data with realistic credit features. No manual intervention needed.

### Backend won't start

1. Ensure `model.pkl` exists: `python models/train_model.py`
2. Check port 8000 is free: `netstat -an | findstr 8000`
3. Check the venv is activated

### Frontend can't connect to backend

1. Ensure the FastAPI backend is running on port 8000
2. Check for firewall blocking localhost connections
3. Try opening `http://localhost:8000/health` directly

---

## 📁 Project Structure

```
xai-audit-platform/
├── backend/
│   ├── main.py           # FastAPI app (POST /predict, GET /audit-log, GET /health)
│   ├── predictor.py      # Model loading and inference
│   ├── explainer.py      # SHAP explanation + plain-language generation
│   ├── translator.py     # Translation with offline fallback
│   ├── audit_log.py      # SQLite append-only logger
│   ├── schemas.py        # Pydantic models
│   └── config.py         # Configuration constants
├── frontend/
│   └── app.py            # Streamlit UI (Customer + Auditor views)
├── models/
│   ├── train_model.py    # Training script
│   ├── model.pkl         # Trained model (generated)
│   └── feature_columns.json
├── tests/                # pytest test suite (28 tests)
├── data/raw/             # Dataset location
├── audit_store/          # SQLite audit database (runtime)
└── docs/
    └── demo_script.md    # 3-minute demo walkthrough
```

---

## 📜 License

Built for Ideathon 2026 Final Round.
