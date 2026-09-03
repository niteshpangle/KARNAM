"""
FastAPI application — main entry point for the XAI Audit Platform backend.

Endpoints:
    POST /predict     — run prediction pipeline (predict → explain → translate → audit)
    GET  /audit-log   — retrieve all audit records
    GET  /health      — health check
    POST /token       — login for JWT
    POST /signup      — register new user
    GET  /dashboard-stats — aggregate statistics
    GET  /predict/{record_id}/pdf — get HTML report
"""

import os
from typing import List

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordRequestForm

from backend.config import MODEL_VERSION
from backend.schemas import (
    PredictRequest,
    PredictionResponse,
    AuditRecord,
    FeatureContribution,
    UserAuth,
    Token
)
from backend.predictor import predict
from backend.explainer import explain, build_plain_language_explanation
from backend.translator import translate
from backend.audit_log import write_record, read_all_records, read_user_records
from backend.auth import (
    authenticate_user, get_password_hash, _get_user_db, 
    verify_password, create_access_token
)
from backend.report_generator import generate_report_html

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = FastAPI(
    title="XAI Audit Platform",
    description="Explainable AI for loan decisions with immutable audit trail",
    version=MODEL_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Auth Endpoints
# ---------------------------------------------------------------------------
@app.post("/signup", response_model=dict)
def signup(user: UserAuth):
    conn = _get_user_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (user.username,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Username already registered")
        
        hashed = get_password_hash(user.password)
        cursor.execute("INSERT INTO users (username, hashed_password, role) VALUES (?, ?, ?)", 
                       (user.username, hashed, 'customer'))
        conn.commit()
        return {"msg": "User created successfully"}
    finally:
        conn.close()

@app.post("/token", response_model=Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = _get_user_db()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT username, hashed_password, role FROM users WHERE username = ?", (form_data.username,))
        row = cursor.fetchone()
        if not row or not verify_password(form_data.password, row[1]):
            raise HTTPException(status_code=401, detail="Incorrect username or password")
        
        access_token = create_access_token(data={"sub": row[0], "role": row[2]})
        return {"access_token": access_token, "token_type": "bearer", "username": row[0], "role": row[2]}
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Core Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "model_version": MODEL_VERSION}


@app.post("/predict", response_model=PredictionResponse)
def predict_endpoint(request: PredictRequest, current_user: dict = Depends(authenticate_user)):
    """
    Full prediction pipeline:
    1. Run model prediction
    2. Compute SHAP explanations
    3. Build plain-language explanation
    4. Translate to requested language
    5. Write to audit log
    6. Return response
    """
    applicant_dict = request.applicant.model_dump()
    language = request.language if request.language in ("en", "hi", "mr") else "hi"

    # 1. Predict
    decision, probability = predict(applicant_dict)

    # 2. Explain
    contributions = explain(applicant_dict)

    # 3. Plain-language explanation
    explanation_en = build_plain_language_explanation(decision, contributions)

    # 4. Translate
    explanation_translated = translate(
        explanation_en, language, decision=decision
    )

    # 5. Write audit record
    top_features_dicts = [c.model_dump() for c in contributions]
    record_id, timestamp = write_record({
        "applicant_input": applicant_dict,
        "decision": decision,
        "probability_of_default": probability,
        "top_features": top_features_dicts,
        "explanation_en": explanation_en,
        "explanation_translated": explanation_translated,
        "language": language,
        "model_version": MODEL_VERSION,
    }, current_user["username"])

    # 6. Return response
    return PredictionResponse(
        decision=decision,
        probability_of_default=round(probability, 4),
        top_features=contributions,
        explanation_en=explanation_en,
        explanation_translated=explanation_translated,
        language=language,
        model_version=MODEL_VERSION,
        timestamp=timestamp,
        record_id=record_id,
    )


@app.get("/audit-log", response_model=List[AuditRecord])
def get_audit_log(current_user: dict = Depends(authenticate_user)):
    """Retrieve the full log for administrators or the caller's records."""
    if current_user["role"] in {"admin", "authority", "auditor"}:
        records = read_all_records()
    else:
        records = read_user_records(current_user["username"])

    audit_records = []
    for r in records:
        top_features = [FeatureContribution(**f) for f in r["top_features"]]
        audit_records.append(
            AuditRecord(
                record_id=r["record_id"],
                username=r.get("username"),
                timestamp=r["timestamp"],
                applicant_input=r["applicant_input"],
                decision=r["decision"],
                probability_of_default=r["probability_of_default"],
                top_features=top_features,
                explanation_en=r["explanation_en"],
                explanation_translated=r["explanation_translated"],
                language=r["language"],
                model_version=r["model_version"],
            )
        )
    return audit_records

@app.get("/dashboard-stats")
def get_dashboard_stats(current_user: dict = Depends(authenticate_user)):
    """Aggregate statistics for the auditor dashboard."""
    if current_user["role"] in {"admin", "authority", "auditor"}:
        records = read_all_records()
    else:
        records = read_user_records(current_user["username"])
        
    total = len(records)
    if total == 0:
        return {"total": 0, "approved": 0, "denied": 0, "avg_prob": 0.0}
    
    approved = sum(1 for r in records if r["decision"] == "approved")
    denied = total - approved
    avg_prob = sum(r["probability_of_default"] for r in records) / total
    
    return {
        "total": total,
        "approved": approved,
        "denied": denied,
        "avg_prob": round(avg_prob, 4)
    }

@app.get("/predict/{record_id}/pdf", response_class=HTMLResponse)
def get_pdf_report(record_id: str, current_user: dict = Depends(authenticate_user)):
    """Return a printable report to authorized audit users."""
    records = read_all_records()
    record = next((r for r in records if r["record_id"] == record_id), None)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    if current_user["role"] not in {"admin", "authority", "auditor"} and record.get(
        "username"
    ) != current_user["username"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return generate_report_html(record)

# ---------------------------------------------------------------------------
# Static Files Serving
# ---------------------------------------------------------------------------
STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
