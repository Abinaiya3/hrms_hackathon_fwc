// employee.js

async function loadProfile() {
    try {
        const profile = await apiCall('/employee/profile');
        if (profile) {
            document.getElementById('profile-card').innerHTML = `
                <div class="flex-between mb-4">
                    <h3 style="margin: 0">${profile.name}</h3>
                    <span class="badge badge-open">${profile.emp_code}</span>
                </div>
                <div class="info-grid">
                    <div class="info-item"><strong>Email:</strong><br>${profile.email}</div>
                    <div class="info-item"><strong>Phone:</strong><br>${profile.phone}</div>
                    <div class="info-item"><strong>Joining Date:</strong><br>${profile.joining_date}</div>
                    <div class="info-item"><strong>Designation:</strong><br>${profile.designation}</div>
                </div>
            `;
        }
    } catch (e) {
        document.getElementById('profile-card').innerHTML = '<p class="text-center" style="color: var(--danger);">Failed to load profile.</p>';
    }
}

async function markAttendance() {
    const btn = document.getElementById('btn-mark-attendance');
    btn.disabled = true;
    btn.innerHTML = 'Marking...';

    const now = new Date();
    const dateStr = now.toISOString().split('T')[0];
    const timeStr = now.toTimeString().split(' ')[0]; // HH:MM:SS

    try {
        await apiCall('/employee/attendance', {
            method: 'POST',
            body: JSON.stringify({
                date: dateStr,
                check_in_time: timeStr,
                status: 'Present'
            })
        });
        alert('Attendance marked successfully!');
        loadAttendance();
    } catch (e) {
        // Error handled in apiCall
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Mark Present (Today)';
    }
}

async function loadAttendance() {
    try {
        const records = await apiCall('/employee/attendance');
        const tbody = document.getElementById('attendance-tbody');
        if (!records || records.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" class="text-center">No attendance records found.</td></tr>';
            return;
        }

        tbody.innerHTML = records.map(r => `
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.05);">
                <td style="padding: 0.5rem 0;">${r.date}</td>
                <td style="padding: 0.5rem 0;">${r.check_in_time}</td>
                <td style="padding: 0.5rem 0;">
                    <span class="badge badge-open" style="font-size: 0.7rem; padding: 0.2rem 0.5rem;">${r.status}</span>
                </td>
            </tr>
        `).join('');
    } catch (e) {
        document.getElementById('attendance-tbody').innerHTML = '<tr><td colspan="3" class="text-center" style="color: var(--danger);">Failed to load.</td></tr>';
    }
}

async function handleLeave(e) {
    e.preventDefault();
    const type = document.getElementById('leave-type').value;
    const reason = document.getElementById('leave-reason').value;
    const start = document.getElementById('leave-start').value;
    const end = document.getElementById('leave-end').value;

    const btn = document.getElementById('btn-apply-leave');
    btn.disabled = true;
    btn.innerHTML = 'Applying...';

    try {
        await apiCall('/employee/leave', {
            method: 'POST',
            body: JSON.stringify({
                leave_type: type,
                reason: reason,
                start_date: start,
                end_date: end
            })
        });
        alert('Leave application submitted!');
        document.getElementById('leave-form').reset();
        loadLeaves();
    } catch (e) {
        // Error handled in apiCall
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Apply Leave';
    }
}

async function loadLeaves() {
    try {
        const leaves = await apiCall('/employee/leave');
        const tbody = document.getElementById('leaves-tbody');
        if (!leaves || leaves.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" class="text-center">No leave applications.</td></tr>';
            return;
        }

        tbody.innerHTML = leaves.map(l => {
            let statusBadge = 'badge-outline';
            if (l.status === 'Approved') statusBadge = 'badge-open';
            if (l.status === 'Rejected') statusBadge = 'badge-closed';
            
            return `
            <tr style="border-bottom: 1px solid rgba(255,255,255,0.05);">
                <td style="padding: 0.5rem 0;">${l.leave_type}</td>
                <td style="padding: 0.5rem 0;">${l.start_date} to ${l.end_date}</td>
                <td style="padding: 0.5rem 0;">
                    <span class="badge ${statusBadge}" style="font-size: 0.7rem; padding: 0.2rem 0.5rem;">${l.status}</span>
                </td>
            </tr>
        `}).join('');
    } catch (e) {
        document.getElementById('leaves-tbody').innerHTML = '<tr><td colspan="3" class="text-center" style="color: var(--danger);">Failed to load.</td></tr>';
    }
}
