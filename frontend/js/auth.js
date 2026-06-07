// Tab Switching Logic
function switchTab(tab) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.auth-form').forEach(f => f.classList.remove('active'));
    
    if (tab === 'hr') {
        document.querySelectorAll('.tab')[0].classList.add('active');
        document.getElementById('hr-login-form').classList.add('active');
    } else if (tab === 'candidate') {
        document.querySelectorAll('.tab')[1].classList.add('active');
        document.getElementById('candidate-login-form').classList.add('active');
    } else if (tab === 'employee') {
        document.querySelectorAll('.tab')[2].classList.add('active');
        document.getElementById('employee-login-form').classList.add('active');
    } else if (tab === 'manager') {
        document.querySelectorAll('.tab')[3].classList.add('active');
        document.getElementById('manager-login-form').classList.add('active');
    }
}

function toggleRegister() {
    const loginForm = document.getElementById('candidate-login-form');
    const registerForm = document.getElementById('candidate-register-form');
    
    if (loginForm.classList.contains('active')) {
        loginForm.classList.remove('active');
        registerForm.classList.add('active');
    } else {
        registerForm.classList.remove('active');
        loginForm.classList.add('active');
    }
}

// Authentication Logic
async function handleLogin(e, roleType) {
    e.preventDefault();
    const prefix = roleType.toLowerCase();
    const email = document.getElementById(`${prefix}-email`).value;
    const password = document.getElementById(`${prefix}-password`).value;

    const formData = new URLSearchParams();
    formData.append('username', email); // OAuth2 expects username
    formData.append('password', password);

    try {
        const data = await apiCall('/auth/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: formData
        });

        if (data && data.access_token) {
            localStorage.setItem('token', data.access_token);
            
            // We should ideally decode JWT or hit a /me endpoint, 
            // but for simplicity we rely on the roleType variable
            localStorage.setItem('role', roleType);
            
            if (roleType === 'HR') {
                window.location.href = '/static/hr_dashboard.html';
            } else if (roleType === 'CANDIDATE') {
                window.location.href = '/static/candidate_dashboard.html';
            } else if (roleType === 'EMPLOYEE') {
                window.location.href = '/static/employee_dashboard.html';
            } else if (roleType === 'MANAGER') {
                window.location.href = '/static/manager_dashboard.html';
            }
        }
    } catch (error) {
        // Error already handled by api.js
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const name = document.getElementById('reg-name').value;
    const email = document.getElementById('reg-email').value;
    const phone = document.getElementById('reg-phone').value;
    const password = document.getElementById('reg-password').value;

    try {
        const data = await apiCall('/auth/register', {
            method: 'POST',
            body: JSON.stringify({ name, email, phone, password })
        });

        if (data) {
            alert('Registration successful! Please login.');
            toggleRegister();
            document.getElementById('candidate-email').value = email;
            document.getElementById('candidate-password').value = password;
        }
    } catch (error) {
        // Error handled
    }
}

// Auto redirect if already logged in
window.onload = () => {
    const token = localStorage.getItem('token');
    const role = localStorage.getItem('role');
    if (token && role) {
        if (role === 'HR') window.location.href = '/static/hr_dashboard.html';
        else if (role === 'CANDIDATE') window.location.href = '/static/candidate_dashboard.html';
        else if (role === 'EMPLOYEE') window.location.href = '/static/employee_dashboard.html';
        else if (role === 'MANAGER') window.location.href = '/static/manager_dashboard.html';
    }
};
