"""
XAI Audit Platform — Streamlit Frontend

Customer View:  Enter applicant data → get prediction + explanation + SHAP chart
Auditor View:   Browse immutable audit log of all past decisions
"""

import streamlit as st
import requests
import matplotlib.pyplot as plt
import matplotlib
import numpy as np

matplotlib.use("Agg")  # non-interactive backend for Streamlit

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BACKEND_URL = "http://localhost:8000"

FEATURE_FIELDS = [
    ("RevolvingUtilizationOfUnsecuredLines", "Credit Utilization Ratio", 0.0, 2.0, 0.5, 0.01,
     "Total balance on credit cards ÷ credit limit"),
    ("age", "Age (years)", 21, 100, 45, 1,
     "Borrower's age in years"),
    ("NumberOfTime30_59DaysPastDueNotWorse", "Late Payments (30-59 days)", 0, 15, 0, 1,
     "Number of times 30-59 days past due"),
    ("DebtRatio", "Debt-to-Income Ratio", 0.0, 5.0, 0.3, 0.01,
     "Monthly debt payments ÷ monthly gross income"),
    ("MonthlyIncome", "Monthly Income ($)", 0.0, 50000.0, 5000.0, 100.0,
     "Monthly income in dollars"),
    ("NumberOfOpenCreditLinesAndLoans", "Open Credit Lines", 0, 50, 8, 1,
     "Number of open loans and credit lines"),
    ("NumberOfTimes90DaysLate", "Late Payments (90+ days)", 0, 15, 0, 1,
     "Number of times 90+ days late"),
    ("NumberRealEstateLoansOrLines", "Real Estate Loans", 0, 10, 1, 1,
     "Number of mortgage and real estate loans"),
    ("NumberOfTime60_89DaysPastDueNotWorse", "Late Payments (60-89 days)", 0, 10, 0, 1,
     "Number of times 60-89 days past due"),
    ("NumberOfDependents", "Number of Dependents", 0.0, 10.0, 1.0, 1.0,
     "Number of dependents in family"),
]

HUMAN_LABELS = {
    "RevolvingUtilizationOfUnsecuredLines": "Credit Utilization",
    "age": "Age",
    "NumberOfTime30_59DaysPastDueNotWorse": "Late Payments (30-59d)",
    "DebtRatio": "Debt-to-Income Ratio",
    "MonthlyIncome": "Monthly Income",
    "NumberOfOpenCreditLinesAndLoans": "Open Credit Lines",
    "NumberOfTimes90DaysLate": "Late Payments (90+d)",
    "NumberRealEstateLoansOrLines": "Real Estate Loans",
    "NumberOfTime60_89DaysPastDueNotWorse": "Late Payments (60-89d)",
    "NumberOfDependents": "Dependents",
}

# ---------------------------------------------------------------------------
# Example applicants for quick demo
# ---------------------------------------------------------------------------
EXAMPLE_LIKELY_DENIED = {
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
}

EXAMPLE_LIKELY_APPROVED = {
    "RevolvingUtilizationOfUnsecuredLines": 0.02,
    "age": 55,
    "NumberOfTime30_59DaysPastDueNotWorse": 0,
    "DebtRatio": 0.05,
    "MonthlyIncome": 12000.0,
    "NumberOfOpenCreditLinesAndLoans": 5,
    "NumberOfTimes90DaysLate": 0,
    "NumberRealEstateLoansOrLines": 2,
    "NumberOfTime60_89DaysPastDueNotWorse": 0,
    "NumberOfDependents": 1.0,
}

EXAMPLE_BORDERLINE = {
    "RevolvingUtilizationOfUnsecuredLines": 0.6,
    "age": 38,
    "NumberOfTime30_59DaysPastDueNotWorse": 2,
    "DebtRatio": 0.8,
    "MonthlyIncome": 4000.0,
    "NumberOfOpenCreditLinesAndLoans": 10,
    "NumberOfTimes90DaysLate": 1,
    "NumberRealEstateLoansOrLines": 1,
    "NumberOfTime60_89DaysPastDueNotWorse": 1,
    "NumberOfDependents": 2.0,
}


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="XAI Audit Platform",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for premium look
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    /* Global font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Sidebar styling */
    .css-1d391kg, [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0f23 0%, #1a1a3e 100%);
    }

    /* Decision badges */
    .decision-approved {
        background: linear-gradient(135deg, #00c853, #00e676);
        color: #003300;
        padding: 20px 40px;
        border-radius: 16px;
        text-align: center;
        font-size: 2em;
        font-weight: 700;
        margin: 20px 0;
        box-shadow: 0 8px 32px rgba(0, 200, 83, 0.3);
        letter-spacing: 2px;
    }

    .decision-denied {
        background: linear-gradient(135deg, #ff1744, #ff5252);
        color: #ffffff;
        padding: 20px 40px;
        border-radius: 16px;
        text-align: center;
        font-size: 2em;
        font-weight: 700;
        margin: 20px 0;
        box-shadow: 0 8px 32px rgba(255, 23, 68, 0.3);
        letter-spacing: 2px;
    }

    /* Explanation box */
    .explanation-box {
        background: linear-gradient(135deg, #1a237e10, #0d47a110);
        border: 1px solid #1a237e30;
        border-radius: 12px;
        padding: 24px;
        margin: 16px 0;
        font-size: 1.15em;
        line-height: 1.7;
    }

    /* Header gradient */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5em;
        font-weight: 700;
        margin-bottom: 0;
    }

    .sub-header {
        color: #666;
        font-size: 1.1em;
        margin-top: 0;
    }

    /* Audit caption */
    .audit-caption {
        background: #fff3e0;
        border-left: 4px solid #ff9800;
        padding: 12px 16px;
        border-radius: 0 8px 8px 0;
        margin: 16px 0;
        font-size: 0.95em;
        color: #e65100;
    }

    /* Metric cards */
    .metric-card {
        background: white;
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.08);
        text-align: center;
    }

    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.3s ease;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🔍 XAI Audit Platform")
    st.markdown("---")
    page = st.radio(
        "Navigation",
        ["🏦 Customer View", "📋 Auditor View"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown(
        "<small style='color: #888;'>Explainable AI for Fair Lending</small>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<small style='color: #888;'>v1.0 — Ideathon 2026</small>",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Helper: SHAP bar chart
# ---------------------------------------------------------------------------
def render_shap_chart(top_features: list):
    """Render a horizontal bar chart of SHAP feature contributions."""
    labels = []
    values = []
    colors = []

    for f in reversed(top_features):  # reversed so largest bar is on top
        human_label = HUMAN_LABELS.get(f["feature_name"], f["feature_name"])
        labels.append(human_label)
        values.append(f["shap_value"])
        colors.append("#ff1744" if f["direction"] == "increases_risk" else "#00c853")

    fig, ax = plt.subplots(figsize=(8, max(2.5, len(labels) * 0.8)))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    bars = ax.barh(labels, values, color=colors, height=0.5, edgecolor="none")

    # Add value labels
    for bar, val in zip(bars, values):
        x_pos = bar.get_width()
        ha = "left" if x_pos >= 0 else "right"
        offset = 0.002 if x_pos >= 0 else -0.002
        ax.text(
            x_pos + offset, bar.get_y() + bar.get_height() / 2,
            f"  {val:.4f}", va="center", ha=ha,
            fontsize=10, fontweight="500", color="#333"
        )

    ax.axvline(x=0, color="#ccc", linewidth=0.8, linestyle="-")
    ax.set_xlabel("SHAP Value (Impact on Default Risk)", fontsize=11, fontweight="500")
    ax.set_title("Feature Contributions to Decision", fontsize=13, fontweight="600", pad=15)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_color("#ddd")
    ax.spines["left"].set_color("#ddd")
    ax.tick_params(axis="both", colors="#555")

    # Legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor="#ff1744", label="Increases Risk (→ Denial)"),
        Patch(facecolor="#00c853", label="Decreases Risk (→ Approval)"),
    ]
    ax.legend(handles=legend_elements, loc="lower right", framealpha=0.9, fontsize=9)

    plt.tight_layout()
    return fig


# ============================================================================
# CUSTOMER VIEW
# ============================================================================
if page == "🏦 Customer View":
    st.markdown('<p class="main-header">Loan Decision Engine</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Get an instant, explainable loan decision powered by AI</p>',
        unsafe_allow_html=True,
    )

    # --- Example applicant quick-load buttons ---
    st.markdown("#### 📋 Quick Examples")
    col_ex1, col_ex2, col_ex3 = st.columns(3)

    with col_ex1:
        if st.button("🔴 Likely Denied", use_container_width=True):
            st.session_state["applicant"] = EXAMPLE_LIKELY_DENIED.copy()
    with col_ex2:
        if st.button("🟢 Likely Approved", use_container_width=True):
            st.session_state["applicant"] = EXAMPLE_LIKELY_APPROVED.copy()
    with col_ex3:
        if st.button("🟡 Borderline Case", use_container_width=True):
            st.session_state["applicant"] = EXAMPLE_BORDERLINE.copy()

    # Initialize session state for applicant data
    if "applicant" not in st.session_state:
        st.session_state["applicant"] = {}

    st.markdown("---")

    # --- Input form ---
    st.markdown("#### 📝 Applicant Information")
    applicant_data = {}

    col1, col2 = st.columns(2)

    for i, (key, label, min_val, max_val, default, step, help_text) in enumerate(FEATURE_FIELDS):
        target_col = col1 if i < 5 else col2
        with target_col:
            # Use session state value if loaded from an example
            current_val = st.session_state.get("applicant", {}).get(key, default)
            if isinstance(min_val, int):
                applicant_data[key] = st.number_input(
                    label, min_value=min_val, max_value=max_val,
                    value=int(current_val), step=step, help=help_text, key=f"input_{key}"
                )
            else:
                applicant_data[key] = st.number_input(
                    label, min_value=min_val, max_value=max_val,
                    value=float(current_val), step=step, help=help_text, key=f"input_{key}"
                )

    st.markdown("---")

    # --- Language selector + submit ---
    col_lang, col_submit = st.columns([1, 2])
    with col_lang:
        language = st.selectbox(
            "🌐 Explanation Language",
            options=["hi", "en", "mr"],
            format_func=lambda x: {"en": "🇬🇧 English", "hi": "🇮🇳 Hindi (हिन्दी)", "mr": "🇮🇳 Marathi (मराठी)"}[x],
        )

    with col_submit:
        st.markdown("<br>", unsafe_allow_html=True)
        submit = st.button("🚀 Get Decision", use_container_width=True, type="primary")

    # --- Results ---
    if submit:
        with st.spinner("Analyzing applicant profile..."):
            try:
                payload = {
                    "applicant": applicant_data,
                    "language": language,
                }
                resp = requests.post(f"{BACKEND_URL}/predict", json=payload, timeout=10)
                resp.raise_for_status()
                result = resp.json()

                # Store in session state for persistence
                st.session_state["last_result"] = result

            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to the backend server. Make sure `uvicorn backend.main:app` is running on port 8000.")
                st.stop()
            except Exception as e:
                st.error(f"❌ Error: {e}")
                st.stop()

    # Display results (from current or previous submission)
    if "last_result" in st.session_state:
        result = st.session_state["last_result"]

        # Decision badge
        if result["decision"] == "approved":
            st.markdown('<div class="decision-approved">✅ APPROVED</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="decision-denied">❌ DENIED</div>', unsafe_allow_html=True)

        # Probability metric
        col_prob, col_model = st.columns(2)
        with col_prob:
            prob_pct = round(result["probability_of_default"] * 100, 1)
            st.metric("Default Probability", f"{prob_pct}%")
        with col_model:
            st.metric("Model Version", result["model_version"])

        # Explanation
        st.markdown("#### 💡 Explanation")
        explanation = result["explanation_translated"] if result["language"] != "en" else result["explanation_en"]
        lang_name = {"en": "English", "hi": "Hindi", "mr": "Marathi"}.get(result["language"], result["language"])
        st.markdown(f'<div class="explanation-box">{explanation}</div>', unsafe_allow_html=True)
        st.caption(f"Language: {lang_name}")

        # Show English version if translated
        if result["language"] != "en":
            with st.expander("View English explanation"):
                st.markdown(f'<div class="explanation-box">{result["explanation_en"]}</div>', unsafe_allow_html=True)

        # SHAP chart
        st.markdown("#### 📊 Feature Impact Analysis")
        fig = render_shap_chart(result["top_features"])
        st.pyplot(fig)
        plt.close(fig)

        # Technical details
        with st.expander("🔧 View Technical Details"):
            st.markdown("**Top Feature Contributions (SHAP values):**")
            for f in result["top_features"]:
                human = HUMAN_LABELS.get(f["feature_name"], f["feature_name"])
                direction = "⬆️ Increases risk" if f["direction"] == "increases_risk" else "⬇️ Decreases risk"
                st.markdown(
                    f"- **{human}**: value={f['value']}, SHAP={f['shap_value']:.4f} ({direction})"
                )

            st.markdown("---")
            st.json({
                "record_id": result["record_id"],
                "timestamp": result["timestamp"],
                "probability_of_default": result["probability_of_default"],
                "model_version": result["model_version"],
            })


# ============================================================================
# AUDITOR VIEW
# ============================================================================
elif page == "📋 Auditor View":
    st.markdown('<p class="main-header">Audit Trail</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Immutable record of all loan decisions</p>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="audit-caption">🔒 This log is <strong>append-only</strong> — no edit or '
        "delete function exists in this system, by design, to preserve audit integrity.</div>",
        unsafe_allow_html=True,
    )

    # Refresh button
    if st.button("🔄 Refresh Audit Log", type="primary"):
        st.rerun()

    # Fetch audit log
    try:
        resp = requests.get(f"{BACKEND_URL}/audit-log", timeout=10)
        resp.raise_for_status()
        records = resp.json()
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to the backend. Ensure the FastAPI server is running.")
        st.stop()
    except Exception as e:
        st.error(f"❌ Error fetching audit log: {e}")
        st.stop()

    if not records:
        st.info("No decisions recorded yet. Use the Customer View to make predictions.")
    else:
        st.markdown(f"**{len(records)}** decisions recorded")

        # Summary table
        table_data = []
        for r in records:
            top_feature = r["top_features"][0]["feature_name"] if r["top_features"] else "N/A"
            human_top = HUMAN_LABELS.get(top_feature, top_feature)
            table_data.append({
                "Timestamp": r["timestamp"][:19].replace("T", " "),
                "Record ID": r["record_id"][:8] + "...",
                "Decision": r["decision"].upper(),
                "Probability": f"{r['probability_of_default']:.2%}",
                "Top Factor": human_top,
                "Model": r["model_version"],
                "Language": r["language"],
            })

        st.dataframe(
            table_data,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Decision": st.column_config.TextColumn("Decision", width="small"),
                "Probability": st.column_config.TextColumn("Default Risk", width="small"),
            },
        )

        # Expandable details per record
        st.markdown("---")
        st.markdown("#### 🔎 Record Details")

        for i, r in enumerate(records):
            with st.expander(
                f"Record {r['record_id'][:8]}... — {r['decision'].upper()} — "
                f"{r['timestamp'][:19].replace('T', ' ')}"
            ):
                col_d1, col_d2 = st.columns(2)

                with col_d1:
                    st.markdown("**Decision Details**")
                    st.markdown(f"- **Decision:** {r['decision'].upper()}")
                    st.markdown(f"- **Default Probability:** {r['probability_of_default']:.2%}")
                    st.markdown(f"- **Model Version:** {r['model_version']}")
                    st.markdown(f"- **Language:** {r['language']}")
                    st.markdown(f"- **Record ID:** `{r['record_id']}`")

                with col_d2:
                    st.markdown("**Applicant Input**")
                    for key, val in r.get("applicant_input", {}).items():
                        human = HUMAN_LABELS.get(key, key)
                        st.markdown(f"- {human}: `{val}`")

                st.markdown("**English Explanation:**")
                st.markdown(f'<div class="explanation-box">{r["explanation_en"]}</div>', unsafe_allow_html=True)

                if r["language"] != "en":
                    lang_name = {"hi": "Hindi", "mr": "Marathi"}.get(r["language"], r["language"])
                    st.markdown(f"**{lang_name} Translation:**")
                    st.markdown(f'<div class="explanation-box">{r["explanation_translated"]}</div>', unsafe_allow_html=True)

                st.markdown("**SHAP Feature Contributions:**")
                for f in r["top_features"]:
                    human = HUMAN_LABELS.get(f["feature_name"], f["feature_name"])
                    direction = "⬆️ Increases risk" if f["direction"] == "increases_risk" else "⬇️ Decreases risk"
                    st.markdown(f"- **{human}**: value={f['value']}, SHAP={f['shap_value']:.4f} ({direction})")
