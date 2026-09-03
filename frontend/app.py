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
import textwrap

matplotlib.use("Agg")  # non-interactive backend for Streamlit

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BACKEND_URL = "http://localhost:8000"


def backend_headers() -> dict:
    """Return the authorization header for the current Streamlit session."""
    token = st.session_state.get("access_token")
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    return headers


def show_login() -> bool:
    """Render login/registration forms and return whether the user has a session."""
    if st.session_state.get("access_token"):
        return True

    st.markdown('<p class="main-header">KARNAM</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Explainable AI for Regulated Industries</p>',
        unsafe_allow_html=True,
    )
    login_tab, register_tab = st.tabs(["Sign in", "Create account"])
    with login_tab:
        st.info("Sign in to run predictions and generate audit reports.")
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Sign in", type="primary")

    with register_tab:
        st.info("Create a customer account to run predictions and view your own audit history.")
        with st.form("register_form"):
            new_username = st.text_input("Username", key="register_username")
            new_password = st.text_input("Password", type="password", key="register_password")
            confirm_password = st.text_input(
                "Confirm password", type="password", key="register_confirm_password"
            )
            register_submitted = st.form_submit_button("Create account", type="primary")

    if register_submitted:
        if not new_username.strip() or not new_password:
            st.error("Username and password are required.")
        elif new_password != confirm_password:
            st.error("Passwords do not match.")
        else:
            try:
                response = requests.post(
                    f"{BACKEND_URL}/signup",
                    json={"username": new_username.strip(), "password": new_password},
                    timeout=10,
                )
                response.raise_for_status()
                st.success("Account created. You can now sign in.")
            except requests.exceptions.ConnectionError:
                st.error("Cannot connect to the backend. Ensure FastAPI is running on port 8000.")
            except requests.exceptions.HTTPError:
                detail = response.json().get("detail", "Could not create account.")
                st.error(detail)
    elif submitted:
        try:
            response = requests.post(
                f"{BACKEND_URL}/token",
                data={"username": username, "password": password},
                timeout=10,
            )
            response.raise_for_status()
            token_data = response.json()
            st.session_state["access_token"] = token_data["access_token"]
            st.session_state["username"] = token_data["username"]
            st.session_state["role"] = token_data["role"]
            st.rerun()
        except requests.exceptions.ConnectionError:
            st.error("Cannot connect to the backend. Ensure FastAPI is running on port 8000.")
        except requests.exceptions.HTTPError:
            st.error("Invalid username or password.")
    return False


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
    "RevolvingUtilizationOfUnsecuredLines": 1.0194,
    "age": 36,
    "NumberOfTime30_59DaysPastDueNotWorse": 0,
    "DebtRatio": 1.5354,
    "MonthlyIncome": 3643.1,
    "NumberOfOpenCreditLinesAndLoans": 5,
    "NumberOfTimes90DaysLate": 0,
    "NumberRealEstateLoansOrLines": 0,
    "NumberOfTime60_89DaysPastDueNotWorse": 2,
    "NumberOfDependents": 0.8,
}

EXAMPLES = {
    "denied": EXAMPLE_LIKELY_DENIED,
    "approved": EXAMPLE_LIKELY_APPROVED,
    "borderline": EXAMPLE_BORDERLINE,
}


def load_example(name: str) -> None:
    """Load every applicant field into stable widget state before rendering."""
    for key, value in EXAMPLES[name].items():
        st.session_state[key] = value
    st.session_state["example_status"] = {
        "denied": "High-risk applicant profile loaded.",
        "approved": "Low-risk applicant profile loaded.",
        "borderline": "Borderline applicant profile loaded.",
    }[name]


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Karnam",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for premium look
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .stApp {
        background:
            radial-gradient(circle at 85% 8%, rgba(52, 89, 151, 0.28), transparent 34%),
            radial-gradient(circle at 12% 92%, rgba(43, 58, 112, 0.22), transparent 32%),
            linear-gradient(135deg, #0b1220 0%, #111b2e 52%, #17243b 100%);
        color: #e8eef7;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a1221 0%, #111c31 100%);
        border-right: 1px solid rgba(148, 163, 184, 0.16);
    }

    [data-testid="stSidebar"] * {
        color: #dbe7f5;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: 1280px;
        padding-top: 2.5rem;
        padding-bottom: 3rem;
    }

    .decision-approved {
        background: linear-gradient(135deg, rgba(16, 94, 76, 0.95), rgba(24, 135, 103, 0.92));
        border: 1px solid rgba(110, 231, 183, 0.4);
        color: #ecfdf5;
        padding: 20px 40px;
        border-radius: 16px;
        text-align: center;
        font-size: 2em;
        font-weight: 700;
        margin: 20px 0;
        box-shadow: 0 12px 28px rgba(7, 67, 54, 0.28);
        letter-spacing: 2px;
    }

    .decision-denied {
        background: linear-gradient(135deg, rgba(125, 45, 58, 0.95), rgba(166, 61, 74, 0.92));
        border: 1px solid rgba(252, 165, 165, 0.4);
        color: #fff1f2;
        padding: 20px 40px;
        border-radius: 16px;
        text-align: center;
        font-size: 2em;
        font-weight: 700;
        margin: 20px 0;
        box-shadow: 0 12px 28px rgba(101, 28, 42, 0.28);
        letter-spacing: 2px;
    }

    /* Explanation box */
    .explanation-box {
        background: linear-gradient(135deg, rgba(30, 49, 82, 0.88), rgba(23, 39, 67, 0.92));
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 12px;
        padding: 24px;
        margin: 16px 0;
        font-size: 1.15em;
        line-height: 1.7;
    }

    .main-header {
        background: linear-gradient(90deg, #f8fbff 0%, #8fc5ff 55%, #b9a7ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5em;
        font-weight: 700;
        margin-bottom: 0;
    }

    .sub-header {
        color: #aebdd2;
        font-size: 1.1em;
        margin-top: 0;
    }

    /* Audit caption */
    .audit-caption {
        background: rgba(125, 92, 34, 0.24);
        border-left: 4px solid #e8b45a;
        padding: 12px 16px;
        border-radius: 0 8px 8px 0;
        margin: 16px 0;
        font-size: 0.95em;
        color: #f4d59a;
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
        min-height: 2.5rem;
        transition: all 0.3s ease;
        border: 1px solid rgba(148, 163, 184, 0.3);
        background: linear-gradient(135deg, #263b5e, #1b2a45);
        color: #f5f8fc;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        border-color: rgba(143, 197, 255, 0.65);
    }

    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #3d72c7, #5b4db4);
        border-color: rgba(163, 183, 255, 0.5);
        box-shadow: 0 8px 20px rgba(50, 79, 153, 0.28);
    }

    [data-testid="stMetric"] {
        background: linear-gradient(135deg, rgba(34, 53, 84, 0.9), rgba(24, 39, 65, 0.9));
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 16px;
        padding: 1rem;
    }

    [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {
        color: #eef5ff;
    }

    div[data-baseweb="input"], div[data-baseweb="select"] {
        background: rgba(17, 30, 51, 0.82);
        border-radius: 10px;
    }

    [data-testid="stNumberInput"] button {
        background: transparent !important;
        border: 0 !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        color: #334155 !important;
        transform: none !important;
        min-height: 0 !important;
    }

    [data-testid="stNumberInput"] > div {
        border: 1px solid rgba(148, 163, 184, 0.38);
        border-radius: 10px;
        overflow: hidden;
        background: #f8fafc;
    }

    .stTextInput label, .stNumberInput label, .stSelectbox label {
        color: #c8d6e8;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------
if not show_login():
    st.stop()

with st.sidebar:
    st.markdown("## KARNAM")
    st.caption("Explainable AI for Regulated Industries")
    if st.session_state.get("access_token"):
        st.caption(f"Signed in as {st.session_state.get('username', 'user')}")
        if st.button("Sign out"):
            for key in ("access_token", "username", "role"):
                st.session_state.pop(key, None)
            st.rerun()
    st.markdown("---")
    pages = ["🏦 Customer View", "📋 Auditor View"]
    page = st.radio(
        "Navigation",
        pages,
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown(
            "<small style='color: #888;'>Transparent. Auditable. Defensible.</small>",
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
        labels.append(textwrap.fill(human_label, width=24))
        values.append(f["shap_value"])
        colors.append("#ff1744" if f["direction"] == "increases_risk" else "#00c853")

    max_abs = max((abs(value) for value in values), default=1.0)
    chart_limit = max(max_abs * 1.35, 0.1)
    fig, ax = plt.subplots(figsize=(9, max(2.8, len(labels) * 0.85)))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    bars = ax.barh(labels, values, color=colors, height=0.5, edgecolor="none")

    # Add value labels
    for bar, val in zip(bars, values):
        x_pos = bar.get_width()
        offset = chart_limit * 0.025
        annotation_x = x_pos + offset if x_pos >= 0 else x_pos - offset
        ha = "left" if x_pos >= 0 else "right"
        ax.text(
            annotation_x, bar.get_y() + bar.get_height() / 2,
            f"{val:.4f}", va="center", ha=ha,
            fontsize=10, fontweight="500", color="#333"
        )

    ax.set_xlim(-chart_limit, chart_limit)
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
    ax.legend(
        handles=legend_elements, loc="upper center", bbox_to_anchor=(0.5, -0.18),
        ncol=2, frameon=False, fontsize=9
    )

    fig.subplots_adjust(left=0.28, right=0.96, top=0.84, bottom=0.25)
    return fig


# ============================================================================
# CUSTOMER VIEW
# ============================================================================
if page == "🏦 Customer View":
    st.markdown('<p class="main-header">KARNAM</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Explainable AI for Regulated Industries · Loan Decision Engine</p>',
        unsafe_allow_html=True,
    )

    # --- Example applicant quick-load buttons ---
    st.markdown("#### Quick Examples")
    st.caption("Load realistic applicant profiles to demonstrate different AI decision scenarios.")

    # Initialize widget state once; examples overwrite these same keys.
    for key, _, _, _, default, _, _ in FEATURE_FIELDS:
        if key not in st.session_state:
            st.session_state[key] = default

    col_ex1, col_ex2, col_ex3 = st.columns(3)

    with col_ex1:
        if st.button("🔴 Likely Denied", use_container_width=True):
            load_example("denied")
            st.rerun()
    with col_ex2:
        if st.button("🟢 Likely Approved", use_container_width=True):
            load_example("approved")
            st.rerun()
    with col_ex3:
        if st.button("🟡 Borderline Case", use_container_width=True):
            load_example("borderline")
            st.rerun()
    if st.session_state.get("example_status"):
        st.success(st.session_state.pop("example_status"))

    # --- Input form ---
    st.markdown("#### Applicant Information")
    applicant_data = {}

    col1, col2 = st.columns(2)

    for i, (key, label, min_val, max_val, default, step, help_text) in enumerate(FEATURE_FIELDS):
        target_col = col1 if i < 5 else col2
        with target_col:
            if isinstance(min_val, int):
                applicant_data[key] = st.number_input(
                    label, min_value=min_val, max_value=max_val,
                    step=step, help=help_text, key=key
                )
            else:
                applicant_data[key] = st.number_input(
                    label, min_value=min_val, max_value=max_val,
                    step=step, help=help_text, key=key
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
                resp = requests.post(
                    f"{BACKEND_URL}/predict",
                    json=payload,
                    headers=backend_headers(),
                    timeout=10,
                )
                if resp.status_code == 401:
                    st.session_state.pop("access_token", None)
                    st.error("Your session expired. Please sign in again.")
                    st.stop()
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
        st.markdown("#### Why was this decision made?")
        st.caption("The explanation below is generated from the model's SHAP analysis.")
        explanation = result["explanation_translated"] if result["language"] != "en" else result["explanation_en"]
        lang_name = {"en": "English", "hi": "Hindi", "mr": "Marathi"}.get(result["language"], result["language"])
        st.markdown(f'<div class="explanation-box">{explanation}</div>', unsafe_allow_html=True)
        st.caption(f"Language: {lang_name}")

        increasing = [
            HUMAN_LABELS.get(feature["feature_name"], feature["feature_name"])
            for feature in result["top_features"]
            if feature["direction"] == "increases_risk"
        ]
        reducing = [
            HUMAN_LABELS.get(feature["feature_name"], feature["feature_name"])
            for feature in result["top_features"]
            if feature["direction"] == "decreases_risk"
        ]
        factor_cols = st.columns(2)
        with factor_cols[0]:
            st.markdown("**Risk Increasing Factors**")
            st.write(", ".join(increasing) if increasing else "None in the top factors")
        with factor_cols[1]:
            st.markdown("**Risk Reducing Factors**")
            st.write(", ".join(reducing) if reducing else "None in the top factors")

        # Show English version if translated
        if result["language"] != "en":
            with st.expander("View English explanation"):
                st.markdown(f'<div class="explanation-box">{result["explanation_en"]}</div>', unsafe_allow_html=True)

        # SHAP chart
        st.markdown("#### Feature Impact Analysis")
        st.caption("How individual factors influenced the AI decision")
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
    st.markdown('<p class="main-header">KARNAM · Audit Trail</p>', unsafe_allow_html=True)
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
        resp = requests.get(
            f"{BACKEND_URL}/audit-log",
            headers=backend_headers(),
            timeout=10,
        )
        if resp.status_code == 401:
            st.session_state.pop("access_token", None)
            st.error("Your session expired. Please sign in again.")
            st.stop()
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
        total = len(records)
        approved = sum(1 for record in records if record["decision"] == "approved")
        denied = total - approved
        average_risk = sum(
            record["probability_of_default"] for record in records
        ) / total
        metric_cols = st.columns(4)
        metric_cols[0].metric("Total Decisions", total)
        metric_cols[1].metric("Approved", approved)
        metric_cols[2].metric("Denied", denied)
        metric_cols[3].metric("Average Risk", f"{average_risk:.1%}")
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
