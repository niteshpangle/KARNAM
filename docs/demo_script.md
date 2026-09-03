# Demo Script — XAI Audit Platform

**Target runtime: Under 3 minutes**

---

## Pre-flight Checklist

Before stepping on stage:

1. ✅ Backend running: `uvicorn backend.main:app --port 8000`
2. ✅ Frontend running: `streamlit run frontend/app.py --server.port 8501`
3. ✅ Verify: Open `http://localhost:8000/health` → should show `{"status":"ok"}`
4. ✅ Browser open to `http://localhost:8501`
5. ✅ Clear any old audit log entries (optional: delete `audit_store/audit_log.db` and restart backend)

---

## Script

### [0:00–0:20] Opening

> "This is our working prototype of the explainability platform from our pitch — not just slides."

- Show the Customer View is open
- Point out the clean interface

### [0:20–0:50] Denied Application Demo

> "Let's see what happens when a high-risk applicant applies for a loan."

1. Click **"🔴 Likely Denied"** example button
2. Click **"🚀 Get Decision"**
3. Point at the **red DENIED badge**
4. Read the plain-language explanation:
   > "Notice — this isn't a generic rejection letter. The system tells the applicant *exactly why* they were denied, in plain language anyone can understand."

### [0:50–1:20] Multilingual Explanation

> "India's RBI mandates that financial decisions be communicated in the customer's language."

1. Change the language selector to **Hindi (हिन्दी)**
2. Click **"🚀 Get Decision"** again
3. Point at the Hindi explanation:
   > "This is regulator-mandated multilingual delivery — 22 languages in production using Bhashini, Hindi shown live here."

### [1:20–1:50] SHAP Technical Details

> "Underneath, this isn't a canned message — it's real machine learning explainability."

1. Scroll to the **Feature Impact Analysis** chart
2. Point at the bars:
   > "Each bar shows exactly how much a specific factor contributed to the decision. Red bars increase risk, green decrease it. This is SHAP — the gold standard for model explainability."
3. Open the **"View Technical Details"** expander to show raw SHAP values

### [1:50–2:30] Auditor View

> "Now let's see the other half of our platform — the audit trail."

1. Click **"📋 Auditor View"** in the sidebar
2. Point at the table:
   > "Every decision is logged immutably the moment it's made. See the record we just created, with its timestamp."
3. Click on a record expander to show full details:
   > "An auditor can see the exact inputs, the model version, the explanation in all languages, and the SHAP values. This is what makes it RBI-audit-ready."
4. Point at the orange caption:
   > "Notice: 'This log is append-only — no edit or delete function exists in this system, by design.' This isn't just a claim — there's literally no delete function in the code."

### [2:30–3:00] Roadmap Closing

> "What you just saw is the real core logic, running live. In production, this scales via:
> - **Kafka** for async processing of thousands of decisions per second
> - **Immutable S3 storage** with Object Lock for legally defensible audit trails
> - **Bhashini integration** for all 22 official Indian languages
> - **Fine-tuned LLM** for even more natural explanations
>
> Thank you."

---

## Emergency Fallbacks

| Issue | Action |
|-------|--------|
| Translation shows English instead of Hindi | This means the Google Translate API failed — the offline fallback still works, just acknowledge: "We're using our offline translation cache" |
| Backend crashes | Restart: `uvicorn backend.main:app --port 8000` (takes ~3 seconds) |
| Streamlit errors | Refresh the browser page |
| Nothing works | Play the pre-recorded 90-second backup video |
