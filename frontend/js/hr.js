// hr.js - Handles logic for HR dashboard and applications

async function loadJobs() {
    const container = document.getElementById('jobs-container');
    try {
        const jobs = await apiCall('/jobs');
        if (!jobs || jobs.length === 0) {
            container.innerHTML = '<p class="text-center" style="grid-column: 1/-1;">No jobs found. Create one!</p>';
            return;
        }

        container.innerHTML = jobs.map(job => `
            <div class="card">
                <div class="flex-between mb-4">
                    <h3 style="margin: 0">${job.title}</h3>
                    <span class="badge ${job.status === 'Open' ? 'badge-open' : 'badge-closed'}">${job.status}</span>
                </div>
                <p style="font-size: 0.875rem; margin-bottom: 1.5rem;">Created: ${new Date(job.created_at).toLocaleDateString()}</p>
                <div class="flex-between">
                    <button onclick="toggleJobStatus(${job.id}, '${job.status}')" class="btn btn-outline" style="padding: 0.5rem 1rem;">
                        ${job.status === 'Open' ? 'Close Job' : 'Open Job'}
                    </button>
                </div>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = '<p class="text-center" style="color: var(--danger); grid-column: 1/-1;">Failed to load jobs.</p>';
    }
}

async function handleCreateJob(e) {
    e.preventDefault();
    const title = document.getElementById('job-title').value;
    const fileInput = document.getElementById('job-pdf');
    const btn = document.getElementById('btn-create');

    if (fileInput.files.length === 0) return;

    const formData = new FormData();
    formData.append('title', title);
    formData.append('job_description_pdf', fileInput.files[0]);

    btn.innerHTML = '<div class="loader"></div> Processing PDF...';
    btn.disabled = true;

    try {
        await apiCall('/jobs/create', {
            method: 'POST',
            body: formData
        });
        
        document.getElementById('jobModal').classList.add('hidden');
        document.getElementById('create-job-form').reset();
        loadJobs();
    } catch (err) {
        // Error shown by api.js
    } finally {
        btn.innerHTML = 'Create & Extract AI Data';
        btn.disabled = false;
    }
}

async function toggleJobStatus(id, currentStatus) {
    const action = currentStatus === 'Open' ? 'close' : 'open';
    try {
        await apiCall(`/jobs/${id}/${action}`, { method: 'PUT' });
        loadJobs();
    } catch (e) {
        // Error handled
    }
}

// --- Applications Page Logic ---

async function loadApplications() {
    const container = document.getElementById('apps-container');
    if (!container) return; // Not on applications page

    try {
        const apps = await apiCall('/applications');
        if (!apps || apps.length === 0) {
            container.innerHTML = '<p class="text-center" style="grid-column: 1/-1;">No high-scoring applications found (Score > 50).</p>';
            return;
        }

        const groupedApps = {};
        apps.forEach(app => {
            const jobTitle = app.job_title || `Job #${app.job_id}`;
            if (!groupedApps[jobTitle]) groupedApps[jobTitle] = [];
            groupedApps[jobTitle].push(app);
        });

        let finalHtml = '';
        
        for (const [jobTitle, jobApps] of Object.entries(groupedApps)) {
            finalHtml += `
                <div style="grid-column: 1/-1; margin-top: 2rem; margin-bottom: 0.5rem;">
                    <h3 style="border-bottom: 2px solid var(--primary); display: inline-block; padding-bottom: 0.25rem; color: #fff;">${jobTitle} Candidates</h3>
                </div>
            `;

            finalHtml += jobApps.map(app => {
                let skills = 'None extracted';
                try {
                    if (app.matched_skills) {
                        const parsed = JSON.parse(app.matched_skills);
                        skills = Array.isArray(parsed) ? parsed.join(', ') : parsed;
                    }
                } catch (e) {
                    skills = app.matched_skills;
                }

                // Interview result section
                let interviewSection = '';
                if (app.interview_status) {
                    const ivDate = app.interview_date
                        ? new Date(`${app.interview_date}T${app.interview_time || '00:00'}`).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
                        : 'N/A';

                    if (app.interview_status === 'Completed' && app.overall_score != null) {
                        const overallColor = app.overall_score >= 70 ? '#22c55e' : app.overall_score >= 50 ? '#f59e0b' : '#ef4444';
                        interviewSection = `
                            <div style="background: rgba(0,0,0,0.25); border-radius: 10px; padding: 1rem; margin-bottom: 1rem;">
                                <div style="font-size: 0.75rem; font-weight: 700; letter-spacing: 0.08em; color: var(--text-secondary); margin-bottom: 0.75rem;">INTERVIEW RESULTS</div>
                                <div style="display: grid; grid-template-columns: repeat(3,1fr); gap: 0.5rem; text-align: center; margin-bottom: 0.75rem;">
                                    <div style="background: rgba(99,102,241,0.15); border-radius: 8px; padding: 0.6rem;">
                                        <div style="font-size: 1.4rem; font-weight: 700; color: #818cf8;">${Number(app.technical_score).toFixed(1)}</div>
                                        <div style="font-size: 0.7rem; color: var(--text-secondary);">Technical</div>
                                    </div>
                                    <div style="background: rgba(99,102,241,0.15); border-radius: 8px; padding: 0.6rem;">
                                        <div style="font-size: 1.4rem; font-weight: 700; color: #818cf8;">${Number(app.communication_score).toFixed(1)}</div>
                                        <div style="font-size: 0.7rem; color: var(--text-secondary);">Communication</div>
                                    </div>
                                    <div style="background: rgba(99,102,241,0.15); border-radius: 8px; padding: 0.6rem;">
                                        <div style="font-size: 1.4rem; font-weight: 700; color: ${overallColor};">${Number(app.overall_score).toFixed(1)}</div>
                                        <div style="font-size: 0.7rem; color: var(--text-secondary);">Overall</div>
                                    </div>
                                </div>
                                ${app.interview_feedback ? `<p style="font-size: 0.8rem; color: var(--text-secondary); font-style: italic; margin: 0;">"${app.interview_feedback}"</p>` : ''}
                            </div>`;
                    } else {
                        interviewSection = `
                            <div style="background: rgba(0,0,0,0.15); border-radius: 8px; padding: 0.75rem; margin-bottom: 1rem; display: flex; align-items: center; gap: 0.5rem;">
                                <span>🕐</span>
                                <span style="font-size: 0.85rem; color: var(--text-secondary);">
                                    Interview scheduled — ${ivDate}
                                    ${app.interview_status === 'Completed' ? '(Awaiting results...)' : '(Pending)'}
                                </span>
                            </div>`;
                    }
                }

                return `
                <div class="card" style="display: flex; flex-direction: column; justify-content: space-between;">
                    <div>
                        <div class="flex-between mb-2">
                            <h3 style="margin: 0">${app.candidate_name || `Candidate #${app.candidate_id}`}</h3>
                            <span class="badge ${getStatusClass(app.status)}">${app.status}</span>
                        </div>
                        <p style="color: var(--text-secondary); margin-bottom: 1rem; font-size: 0.875rem;">${app.candidate_email || 'No email'}</p>
                        
                        <p style="margin-bottom: 0.5rem; font-size: 0.875rem;"><strong>Skills:</strong> ${skills}</p>
                        <p style="margin-bottom: 1rem; font-size: 0.875rem;"><a href="/${app.resume_pdf}" target="_blank" style="color: var(--primary);">📄 View Resume</a></p>

                        <div style="background: rgba(0,0,0,0.2); padding: 0.75rem 1rem; border-radius: 8px; margin-bottom: 1rem; display: flex; align-items: center; justify-content: space-between;">
                            <div>
                                <div style="font-size: 1.75rem; font-weight: 700; color: var(--secondary);">${app.resume_score}%</div>
                                <div style="font-size: 0.75rem; color: var(--text-secondary);">AI Resume Match</div>
                            </div>
                        </div>

                        ${interviewSection}
                    </div>
                    
                    <div class="grid" style="grid-template-columns: 1fr 1fr; gap: 0.5rem; margin-top: 1rem;">
                        ${getAppActions(app)}
                    </div>
                </div>
            `}).join('');
        }

        container.innerHTML = finalHtml;

    } catch (e) {
        container.innerHTML = '<p class="text-center" style="color: var(--danger); grid-column: 1/-1;">Failed to load applications.</p>';
    }
}

function getStatusClass(status) {
    switch(status) {
        case 'Applied': return 'badge-open';
        case 'Shortlisted': return 'badge-open';
        case 'Selected': return 'badge-open';
        case 'Rejected': return 'badge-closed';
        default: return 'badge-outline';
    }
}

function getAppActions(app) {
    if (app.status === 'Applied') {
        return `
            <button onclick="updateAppStatus(${app.id}, 'shortlist')" class="btn btn-success" style="padding: 0.5rem;">Shortlist</button>
            <button onclick="updateAppStatus(${app.id}, 'reject')" class="btn btn-danger" style="padding: 0.5rem;">Reject</button>
        `;
    } else if (app.status === 'Shortlisted') {
        const interviewScheduled = !!app.interview_status;
        const interviewDone = app.interview_status === 'Completed';
        return `
            ${!interviewScheduled
                ? `<button onclick="openScheduleModal(${app.id})" class="btn btn-primary" style="padding: 0.5rem; grid-column: 1/-1;">📅 Schedule Interview</button>`
                : interviewDone
                    ? `<button onclick="openHireModal(${app.id})" class="btn btn-success" style="padding: 0.5rem; grid-column: 1/-1;">✅ Select Candidate (Hire)</button>`
                    : `<button class="btn btn-outline" style="padding: 0.5rem; grid-column: 1/-1; opacity:0.6; cursor:not-allowed;" disabled>⏳ Awaiting Interview Completion</button>`
            }
            <button onclick="updateAppStatus(${app.id}, 'reject')" class="btn btn-danger" style="padding: 0.5rem; grid-column: 1/-1;">Reject</button>
        `;
    } else if (app.status === 'Selected') {
        return `<div class="text-center" style="grid-column: 1/-1; color: #22c55e; font-weight: 600;">🎉 Hired</div>`;
    } else if (app.status === 'Rejected') {
        return `<div class="text-center" style="grid-column: 1/-1; color: var(--danger); font-weight: 600;">❌ Rejected</div>`;
    }
    return '';
}

async function updateAppStatus(id, action) {
    try {
        await apiCall(`/applications/${id}/${action}`, { method: 'PUT' });
        loadApplications();
    } catch (e) {
        // Error handled
    }
}

let currentScheduleAppId = null;

function openScheduleModal(appId) {
    currentScheduleAppId = appId;
    document.getElementById('scheduleModal').classList.remove('hidden');
}

async function handleSchedule(e) {
    e.preventDefault();
    if (!currentScheduleAppId) return;

    const date = document.getElementById('int-date').value;
    const time = document.getElementById('int-time').value;

    const btn = document.getElementById('btn-schedule');
    btn.disabled = true;
    btn.innerHTML = 'Scheduling...';

    try {
        await apiCall(`/interview/schedule?application_id=${currentScheduleAppId}`, {
            method: 'POST',
            body: JSON.stringify({ interview_date: date, interview_time: time + ":00" })
        });
        document.getElementById('scheduleModal').classList.add('hidden');
        alert("Interview scheduled successfully!");
        loadApplications();
    } catch (err) {
        // Error handled
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Confirm Schedule';
    }
}

let currentHireAppId = null;

function openHireModal(appId) {
    currentHireAppId = appId;
    document.getElementById('hireModal').classList.remove('hidden');
}

async function handleHire(e) {
    e.preventDefault();
    if (!currentHireAppId) return;

    const joinDate = document.getElementById('join-date').value;
    const email = document.getElementById('hire-email').value;
    const password = document.getElementById('hire-password').value;
    const designation = document.getElementById('hire-designation').value;

    const btn = document.getElementById('btn-hire-confirm');
    btn.disabled = true;
    btn.innerHTML = 'Hiring...';

    try {
        await apiCall(`/applications/${currentHireAppId}/select`, {
            method: 'PUT',
            body: JSON.stringify({
                joining_date: joinDate,
                company_email: email,
                password: password,
                designation: designation
            })
        });
        document.getElementById('hireModal').classList.add('hidden');
        alert("Candidate Hired!");
        loadApplications();
    } catch (err) {
        // Error handled
    } finally {
        btn.disabled = false;
        btn.innerHTML = 'Confirm Hire';
    }
}
