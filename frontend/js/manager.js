// manager.js

async function loadAttendance() {
    try {
        const records = await apiCall('/manager/attendance');
        const tbody = document.getElementById('attendance-tbody');
        if (!records || records.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center">No attendance records.</td></tr>';
            return;
        }

        tbody.innerHTML = records.map(r => `
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.05);">
                <td style="padding: 0.5rem 0;">ID: ${r.employee_id}</td>
                <td style="padding: 0.5rem 0;">${r.date}</td>
                <td style="padding: 0.5rem 0;">${r.check_in_time}</td>
                <td style="padding: 0.5rem 0;">
                    <span class="badge badge-open" style="font-size: 0.7rem; padding: 0.2rem 0.5rem;">${r.status}</span>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        document.getElementById('attendance-tbody').innerHTML = '<tr><td colspan="4" class="text-center" style="color: var(--danger);">Failed to load.</td></tr>';
    }
}

async function loadLeaves() {
    try {
        const leaves = await apiCall('/manager/leaves');
        const tbody = document.getElementById('leaves-tbody');
        if (!leaves || leaves.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center">No leave applications.</td></tr>';
            return;
        }

        tbody.innerHTML = leaves.map(l => {
            let statusBadge = 'badge-outline';
            if (l.status === 'Approved') statusBadge = 'badge-open';
            if (l.status === 'Rejected') statusBadge = 'badge-closed';
            
            let actions = '';
            if (l.status === 'Pending') {
                actions = `
                    <button onclick="updateLeave(${l.id}, 'approve')" class="btn btn-success" style="padding: 0.25rem 0.5rem; font-size: 0.75rem;">Approve</button>
                    <button onclick="updateLeave(${l.id}, 'reject')" class="btn btn-danger" style="padding: 0.25rem 0.5rem; font-size: 0.75rem;">Reject</button>
                `;
            } else {
                actions = `<span style="font-size: 0.8rem; color: var(--text-secondary);">-</span>`;
            }

            return `
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.05);">
                <td style="padding: 0.5rem 0;">${l.employee_name || 'ID: ' + l.employee_id}</td>
                <td style="padding: 0.5rem 0;">${l.reason}</td>
                <td style="padding: 0.5rem 0;">${l.start_date} to ${l.end_date}</td>
                <td style="padding: 0.5rem 0;">
                    <span class="badge ${statusBadge}" style="font-size: 0.7rem; padding: 0.2rem 0.5rem;">${l.status}</span>
                </td>
                <td style="padding: 0.5rem 0;">${actions}</td>
            </tr>
        `}).join('');
    } catch (e) {
        document.getElementById('leaves-tbody').innerHTML = '<tr><td colspan="5" class="text-center" style="color: var(--danger);">Failed to load.</td></tr>';
    }
}

async function updateLeave(id, action) {
    try {
        await apiCall(`/manager/leaves/${id}/${action}`, { method: 'PUT' });
        loadLeaves(); // Reload leaves
    } catch (e) {
        // Error handled in apiCall
    }
}
