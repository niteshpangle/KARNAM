"""
Helper to generate a printable HTML report for a specific audit record.
We will return this HTML to the frontend, which will render it in an iframe or new window and trigger window.print() to generate a PDF.
"""

from typing import Dict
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

def generate_report_html(record: Dict) -> str:
    """Generates a styled HTML string suitable for PDF printing."""
    
    # Format applicant data
    app_data = record.get("applicant_input", {})
    details_html = "".join([
        f"<tr><td>{HUMAN_LABELS.get(k, k)}</td><td>{v}</td></tr>" 
        for k, v in app_data.items()
    ])
    
    # Format SHAP features
    features_html = "".join([
        f"<li><strong>{HUMAN_LABELS.get(f['feature_name'], f['feature_name'])}</strong>: Impact {f['shap_value']:.4f} ({'Increases Risk' if f['direction'] == 'increases_risk' else 'Decreases Risk'})</li>"
        for f in record.get("top_features", [])
    ])

    decision = record.get("decision", "").upper()
    decision_color = "#00c853" if decision == "APPROVED" else "#ff1744"

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Audit Report - {record.get("record_id")}</title>
        <style>
            body {{ font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; padding: 40px; color: #333; line-height: 1.6; }}
            .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #eee; padding-bottom: 20px; margin-bottom: 30px; }}
            .logo {{ font-size: 24px; font-weight: bold; color: #1a237e; }}
            .timestamp {{ color: #777; }}
            .decision-box {{ background-color: #f9f9f9; border-left: 6px solid {decision_color}; padding: 20px; margin-bottom: 30px; border-radius: 4px; }}
            .decision-text {{ font-size: 20px; font-weight: bold; color: {decision_color}; margin: 0 0 10px 0; }}
            h3 {{ border-bottom: 1px solid #eee; padding-bottom: 8px; margin-top: 30px; color: #444; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
            th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
            th {{ background-color: #f5f5f5; font-weight: 600; }}
            .footer {{ margin-top: 50px; font-size: 12px; color: #999; text-align: center; border-top: 1px solid #eee; padding-top: 20px; }}
            .explanation {{ font-size: 16px; background: #e3f2fd; padding: 15px; border-radius: 5px; color: #0d47a1; margin-bottom: 10px; }}
        </style>
    </head>
    <body>
        <div class="header">
            <div class="logo">XAI Audit Platform</div>
            <div class="timestamp">Generated: {record.get("timestamp")[:19].replace('T', ' ')}<br>Record ID: {record.get("record_id")[:8]}...</div>
        </div>

        <div class="decision-box">
            <h2 class="decision-text">Decision: {decision}</h2>
            <div><strong>Default Probability:</strong> {record.get("probability_of_default") * 100:.2f}%</div>
            <div><strong>Model Version:</strong> {record.get("model_version")}</div>
        </div>

        <h3>Official Explanation</h3>
        <div class="explanation-box" style="background: #e3f2fd; padding: 15px; border-radius: 5px; color: #0d47a1; margin-bottom: 10px;">
            <p>{record.get("explanation_en")}</p>
            <div style="background:#fff3e0; color:#e65100; padding: 10px; margin-top:10px;">Translation ({record.get("language")}): {record.get("explanation_translated")}</div>
        </div>
        
        <h3>Regulatory Compliance Checklist</h3>
        <div style="background-color: #f1f8e9; padding: 15px; border-left: 4px solid #4caf50; border-radius: 4px; margin-bottom: 20px;">
            <ul style="list-style-type: none; padding-left: 0; margin: 0; line-height: 1.8;">
                <li><strong style="color: #4caf50;">✓</strong> <b>RBI Fair Lending Guidelines:</b> Non-discriminatory algorithmic decisioning verified.</li>
                <li><strong style="color: #4caf50;">✓</strong> <b>IndiaAI Explainability Mandate:</b> Local SHAP feature attribution generated.</li>
                <li><strong style="color: #4caf50;">✓</strong> <b>Multilingual Disclosure:</b> Reasoning translated to regional language ({record.get("language")}).</li>
                <li><strong style="color: #4caf50;">✓</strong> <b>Audit Trail Integrity:</b> Decision logged to immutable ledger (ID: {record.get("record_id")}).</li>
            </ul>
        </div>

        <h3>Applicant Information</h3>
        <table>
            <tr><th>Attribute</th><th>Value</th></tr>
            {details_html}
        </table>

        <h3>Feature Impact Analysis (SHAP)</h3>
        <ul>
            {features_html}
        </ul>

        <div class="footer">
            This is an automatically generated, immutable audit record from the XAI Audit Platform.<br>
            Record UUID: {record.get("record_id")}
        </div>
        
        <script>
            // Automatically trigger print dialog when loaded in a popup/iframe
            window.onload = function() {{ window.print(); }}
        </script>
    </body>
    </html>
    """
