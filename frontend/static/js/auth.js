/**
 * Authentication management
 */
const Auth = {
    token: localStorage.getItem('token'),
    username: localStorage.getItem('username'),
    role: localStorage.getItem('role'),

    setSession(token, username, role) {
        this.token = token;
        this.username = username;
        this.role = role;
        localStorage.setItem('token', token);
        localStorage.setItem('username', username);
        localStorage.setItem('role', role);
    },

    clearSession() {
        this.token = null;
        this.username = null;
        this.role = null;
        localStorage.removeItem('token');
        localStorage.removeItem('username');
        localStorage.removeItem('role');
    },

    isAuthenticated() {
        return !!this.token;
    },

    getHeaders() {
        return {
            'Authorization': `Bearer ${this.token}`,
            'Content-Type': 'application/json'
        };
    }
};

// UI Elements
const ui = {
    authView: document.getElementById('auth-view'),
    customerView: document.getElementById('customer-view'),
    auditorView: document.getElementById('auditor-view'),
    navLinks: document.getElementById('nav-links'),
    
    authForm: document.getElementById('auth-form'),
    authTitle: document.getElementById('auth-title'),
    authBtn: document.getElementById('auth-submit'),
    authError: document.getElementById('auth-error'),
    toggleBtn: document.getElementById('auth-toggle-btn'),
    toggleText: document.getElementById('auth-toggle-text'),
    
    overlay: document.getElementById('loading-overlay')
};

let isLoginMode = true;

// Init
function initAuth() {
    if (Auth.isAuthenticated()) {
        showView(Auth.role === 'customer' ? 'customer' : 'auditor');
    } else {
        showView('auth');
    }

    ui.toggleBtn.addEventListener('click', (e) => {
        e.preventDefault();
        isLoginMode = !isLoginMode;
        ui.authTitle.textContent = isLoginMode ? 'Welcome Back' : 'Create Account';
        ui.authBtn.textContent = isLoginMode ? 'Sign In' : 'Sign Up';
        ui.toggleText.textContent = isLoginMode ? "Don't have an account?" : "Already have an account?";
        ui.toggleBtn.textContent = isLoginMode ? 'Sign Up' : 'Sign In';
        ui.authError.textContent = '';
    });

    ui.authForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const u = document.getElementById('auth-username').value;
        const p = document.getElementById('auth-password').value;
        
        ui.overlay.classList.remove('hidden');
        ui.authError.textContent = '';
        
        try {
            if (isLoginMode) {
                // Login requires form-urlencoded for OAuth2 setup in FastAPI
                const formData = new URLSearchParams();
                formData.append('username', u);
                formData.append('password', p);
                
                const res = await fetch('/token', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                    body: formData
                });
                
                if (!res.ok) throw new Error('Invalid credentials');
                
                const data = await res.json();
                Auth.setSession(data.access_token, data.username, data.role);
                showView(Auth.role === 'customer' ? 'customer' : 'auditor');
                app.init(); // Initialize main app data
            } else {
                const res = await fetch('/signup', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({username: u, password: p})
                });
                
                if (!res.ok) {
                    const data = await res.json();
                    throw new Error(data.detail || 'Signup failed');
                }
                
                ui.authError.style.color = '#00E676';
                ui.authError.textContent = 'Account created! Please sign in.';
                setTimeout(() => ui.toggleBtn.click(), 1500);
            }
        } catch (err) {
            ui.authError.style.color = '#FF1744';
            ui.authError.textContent = err.message;
        } finally {
            ui.overlay.classList.add('hidden');
        }
    });

    document.getElementById('btn-logout').addEventListener('click', () => {
        Auth.clearSession();
        showView('auth');
    });
}

function showView(viewName) {
    ui.authView.classList.add('hidden');
    ui.customerView.classList.add('hidden');
    ui.auditorView.classList.add('hidden');
    document.getElementById('profile-view').classList.add('hidden');
    
    // Deactivate all nav buttons first
    document.getElementById('btn-customer').classList.remove('active');
    document.getElementById('btn-customer-apps').classList.remove('active');
    document.getElementById('btn-auditor').classList.remove('active');
    document.getElementById('btn-profile').classList.remove('active');
    
    // Check role to toggle button visibility completely
    if (Auth.role === 'customer') {
        document.getElementById('btn-auditor').classList.add('hidden');
        document.getElementById('btn-customer-apps').classList.remove('hidden');
    } else {
        document.getElementById('btn-auditor').classList.remove('hidden');
        document.getElementById('btn-customer-apps').classList.add('hidden');
    }
    
    if (viewName === 'auth') {
        ui.authView.classList.remove('hidden');
        ui.navLinks.classList.add('hidden');
    } else {
        ui.navLinks.classList.remove('hidden');
        
        if (viewName === 'customer') {
            ui.customerView.classList.remove('hidden');
            document.getElementById('btn-customer').classList.add('active');
        } else if (viewName === 'auditor') {
            ui.auditorView.classList.remove('hidden');
            if (Auth.role === 'customer') {
                document.getElementById('btn-customer-apps').classList.add('active');
            } else {
                document.getElementById('btn-auditor').classList.add('active');
            }
            app.loadAuditLog();
        } else if (viewName === 'profile') {
            document.getElementById('profile-view').classList.remove('hidden');
            document.getElementById('btn-profile').classList.add('active');
            document.getElementById('profile-username').textContent = Auth.username;
            document.getElementById('profile-role').textContent = Auth.role.toUpperCase();
        }
    }
}

document.getElementById('btn-customer').addEventListener('click', () => showView('customer'));
document.getElementById('btn-customer-apps').addEventListener('click', () => showView('auditor'));
document.getElementById('btn-auditor').addEventListener('click', () => showView('auditor'));
document.getElementById('btn-profile').addEventListener('click', () => showView('profile'));

document.addEventListener('DOMContentLoaded', initAuth);
