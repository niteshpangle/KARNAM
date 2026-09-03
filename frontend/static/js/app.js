/**
 * Main Application Logic
 */

const HUMAN_LABELS = {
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
};

const EXAMPLES = {
    denied: {
        "RevolvingUtilizationOfUnsecuredLines": 1.5, "age": 25, "NumberOfTime30_59DaysPastDueNotWorse": 8,
        "DebtRatio": 3.0, "MonthlyIncome": 1500, "NumberOfOpenCreditLinesAndLoans": 15,
        "NumberOfTimes90DaysLate": 5, "NumberRealEstateLoansOrLines": 0, "NumberOfTime60_89DaysPastDueNotWorse": 4,
        "NumberOfDependents": 4
    },
    approved: {
        "RevolvingUtilizationOfUnsecuredLines": 0.02, "age": 55, "NumberOfTime30_59DaysPastDueNotWorse": 0,
        "DebtRatio": 0.05, "MonthlyIncome": 12000, "NumberOfOpenCreditLinesAndLoans": 5,
        "NumberOfTimes90DaysLate": 0, "NumberRealEstateLoansOrLines": 2, "NumberOfTime60_89DaysPastDueNotWorse": 0,
        "NumberOfDependents": 1
    },
    borderline: {
        "RevolvingUtilizationOfUnsecuredLines": 0.6, "age": 38, "NumberOfTime30_59DaysPastDueNotWorse": 2,
        "DebtRatio": 0.8, "MonthlyIncome": 4000, "NumberOfOpenCreditLinesAndLoans": 10,
        "NumberOfTimes90DaysLate": 1, "NumberRealEstateLoansOrLines": 1, "NumberOfTime60_89DaysPastDueNotWorse": 1,
        "NumberOfDependents": 2
    }
};

let shapChartInstance = null;
let currentRecordId = null;

const app = {
    init() {
        document.getElementById('prediction-form').addEventListener('submit', this.handlePrediction.bind(this));
        
        // Auto-refresh language
        document.getElementById('language').addEventListener('change', () => {
            if (currentRecordId) this.handlePrediction(new Event('submit'));
        });
    },

    loadExample(type) {
        const data = EXAMPLES[type];
        for (const [key, value] of Object.entries(data)) {
            const el = document.getElementById(key);
            if(el) el.value = value;
        }
    },

    async handlePrediction(e) {
        e.preventDefault();
        
        // Gather data
        const applicant = {};
        for (const key of Object.keys(EXAMPLES.denied)) {
            applicant[key] = parseFloat(document.getElementById(key).value) || 0;
        }
        const lang = document.getElementById('language').value;

        document.getElementById('loading-overlay').classList.remove('hidden');

        try {
            const res = await fetch('/predict', {
                method: 'POST',
                headers: Auth.getHeaders(),
                body: JSON.stringify({ applicant: applicant, language: lang })
            });

            if (res.status === 401) { Auth.clearSession(); location.reload(); return; }
            if (!res.ok) throw new Error("Prediction failed");

            const data = await res.json();
            this.renderResults(data);
        } catch (err) {
            alert(err.message);
        } finally {
            document.getElementById('loading-overlay').classList.add('hidden');
        }
    },

    renderResults(data) {
        currentRecordId = data.record_id;
        document.getElementById('results-section').classList.remove('hidden');
        
        // Badge
        const badge = document.getElementById('decision-badge');
        badge.className = 'decision-badge ' + (data.decision === 'approved' ? 'badge-approved' : 'badge-denied');
        document.getElementById('decision-text').textContent = data.decision.toUpperCase();

        // Stats
        document.getElementById('risk-value').textContent = (data.probability_of_default * 100).toFixed(1) + '%';
        document.getElementById('model-version').textContent = data.model_version.split('-')[0];
        document.getElementById('current-record-id').textContent = 'ID: ' + data.record_id.substring(0,8);

        // Explanation
        const expEl = document.getElementById('explanation-text');
        const engEl = document.getElementById('explanation-english');
        const toggleBtn = document.getElementById('toggle-eng-btn');
        
        if (data.language === 'en') {
            expEl.textContent = data.explanation_en;
            engEl.classList.add('hidden');
            toggleBtn.classList.add('hidden');
        } else {
            expEl.textContent = data.explanation_translated;
            engEl.textContent = data.explanation_en;
            engEl.classList.add('hidden');
            toggleBtn.classList.remove('hidden');
            toggleBtn.textContent = 'View English Version';
        }

        this.renderChart(data.top_features);
    },

    toggleEnglish() {
        const engEl = document.getElementById('explanation-english');
        const btn = document.getElementById('toggle-eng-btn');
        if (engEl.classList.contains('hidden')) {
            engEl.classList.remove('hidden');
            btn.textContent = 'Hide English Version';
        } else {
            engEl.classList.add('hidden');
            btn.textContent = 'View English Version';
        }
    },

    renderChart(features) {
        const ctx = document.getElementById('shapChart').getContext('2d');
        
        // Prepare data (reverse so largest is at top of horizontal chart)
        const labels = [];
        const values = [];
        const bgColors = [];
        
        [...features].reverse().forEach(f => {
            labels.push(HUMAN_LABELS[f.feature_name] || f.feature_name);
            values.push(f.shap_value);
            bgColors.push(f.direction === 'increases_risk' ? '#FF1744' : '#00E676');
        });

        if (shapChartInstance) shapChartInstance.destroy();

        Chart.defaults.color = '#a0a0b8';
        Chart.defaults.font.family = "'Inter', sans-serif";

        shapChartInstance = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: bgColors,
                    borderRadius: 4,
                    barThickness: 20
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function(ctx) { return 'Impact: ' + ctx.raw.toFixed(4); }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: { color: 'rgba(255,255,255,0.05)' },
                        title: { display: true, text: 'SHAP Value (Impact)', color: '#a0a0b8' }
                    },
                    y: {
                        grid: { display: false }
                    }
                }
            }
        });
    },

    async loadAuditLog() {
        document.getElementById('loading-overlay').classList.remove('hidden');
        
        if (Auth.role === 'customer') {
            document.getElementById('auditor-title').textContent = "My Applications";
            document.getElementById('auditor-subtitle').textContent = "History of your loan applications";
            document.getElementById('auditor-caption').classList.add('hidden');
            document.getElementById('auditor-table-title').textContent = "My Past Decisions";
        } else {
            document.getElementById('auditor-title').textContent = "Audit Trail Dashboard";
            document.getElementById('auditor-subtitle').textContent = "Immutable ledger of all AI decisions";
            document.getElementById('auditor-caption').classList.remove('hidden');
            document.getElementById('auditor-table-title').textContent = "Decision Ledger";
        }
        
        try {
            // Stats
            const statsRes = await fetch('/dashboard-stats', { headers: Auth.getHeaders() });
            if (statsRes.ok) {
                const s = await statsRes.json();
                document.getElementById('stat-total').textContent = s.total;
                document.getElementById('stat-approved').textContent = s.approved;
                document.getElementById('stat-denied').textContent = s.denied;
                document.getElementById('stat-risk').textContent = (s.avg_prob * 100).toFixed(1) + '%';
            }

            // Log Table
            const res = await fetch('/audit-log', { headers: Auth.getHeaders() });
            if (res.status === 401) { Auth.clearSession(); location.reload(); return; }
            if (!res.ok) throw new Error("Failed to load audit log");
            
            const records = await res.json();
            const tbody = document.getElementById('audit-tbody');
            tbody.innerHTML = '';
            
            records.forEach(r => {
                const tr = document.createElement('tr');
                const dt = new Date(r.timestamp).toLocaleString();
                const badgeClass = r.decision === 'approved' ? 'badge approved' : 'badge denied';
                const topFactor = r.top_features.length > 0 ? HUMAN_LABELS[r.top_features[0].feature_name] : 'N/A';
                
                tr.innerHTML = `
                    <td>${dt}</td>
                    <td style="font-family:monospace">${r.record_id.substring(0,8)}</td>
                    <td><span class="${badgeClass}">${r.decision.toUpperCase()}</span></td>
                    <td>${(r.probability_of_default * 100).toFixed(1)}%</td>
                    <td>${topFactor}</td>
                    <td>
                        <a href="/predict/${r.record_id}/pdf" target="_blank" class="download-icon" title="Download Report">📄</a>
                    </td>
                `;
                tbody.appendChild(tr);
            });
        } catch(err) {
            console.error(err);
        } finally {
            document.getElementById('loading-overlay').classList.add('hidden');
        }
    },

    downloadPdf() {
        if (!currentRecordId) return;
        window.open(`/predict/${currentRecordId}/pdf`, '_blank');
    }
};
