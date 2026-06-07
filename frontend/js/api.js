const BASE_URL = 'http://localhost:8000';

async function apiCall(endpoint, options = {}) {
    const token = localStorage.getItem('token');
    
    const headers = {
        ...options.headers
    };

    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    // Do not set Content-Type if it's FormData (browser will set it with boundary)
    if (!(options.body instanceof FormData) && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
    }

    try {
        const response = await fetch(`${BASE_URL}${endpoint}`, {
            ...options,
            headers
        });

        if (response.status === 401) {
            // Unauthorized, clear token and redirect to login
            localStorage.removeItem('token');
            localStorage.removeItem('role');
            window.location.href = '/static/index.html';
            return null;
        }

        const data = await response.json().catch(() => null);

        if (!response.ok) {
            let errorMsg = 'An error occurred';
            if (data && data.detail) {
                if (typeof data.detail === 'string') {
                    errorMsg = data.detail;
                } else if (Array.isArray(data.detail)) {
                    errorMsg = data.detail.map(e => `${e.loc ? e.loc[e.loc.length - 1] : ''}: ${e.msg}`).join('\n');
                } else {
                    errorMsg = JSON.stringify(data.detail);
                }
            }
            throw new Error(errorMsg);
        }

        return data;
    } catch (error) {
        console.error('API Error:', error);
        alert(error.message);
        throw error;
    }
}

function logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('role');
    window.location.href = '/static/index.html';
}

function checkAuth(requiredRole) {
    const token = localStorage.getItem('token');
    const role = localStorage.getItem('role');

    if (!token || !role) {
        window.location.href = '/static/index.html';
        return false;
    }

    if (requiredRole && role !== requiredRole) {
        window.location.href = '/static/index.html';
        return false;
    }

    return true;
}

// Attach logout to global window object
window.logout = logout;
