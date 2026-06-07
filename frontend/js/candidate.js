// candidate.js

async function loadCandidateProfile() {
    try {
        const user = await apiCall('/auth/me');
        if (user) {
            document.getElementById('candidate-name').textContent = `Welcome, ${user.name}!`;
            document.getElementById('candidate-email').textContent = user.email;

            if (user.employee_record) {
                document.getElementById('hire-banner').classList.remove('hidden');
                const jDate = new Date(user.employee_record.joining_date);
                document.getElementById('candidate-join-date').textContent = jDate.toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
                
                document.getElementById('emp-email').textContent = user.employee_record.email;
                document.getElementById('emp-password').textContent = user.employee_record.initial_password || "N/A";
            }
        }
    } catch (e) {
        console.error("Failed to load profile", e);
    }
}

async function loadOpenJobs() {
    const container = document.getElementById('open-jobs-container');
    try {
        const jobs = await apiCall('/candidate/jobs');
        if (!jobs || jobs.length === 0) {
            container.innerHTML = '<p class="text-center" style="grid-column: 1/-1;">No open jobs available at the moment.</p>';
            return;
        }

        container.innerHTML = jobs.map(job => `
            <div class="card">
                <div class="flex-between mb-4">
                    <h3 style="margin: 0">${job.title}</h3>
                </div>
                <p style="font-size: 0.875rem; margin-bottom: 1.5rem;">Posted on: ${new Date(job.created_at).toLocaleDateString()}</p>
                <button onclick="openApplyModal(${job.id}, '${job.title}')" class="btn btn-primary" style="width: 100%;">
                    Apply Now
                </button>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = '<p class="text-center" style="color: var(--danger); grid-column: 1/-1;">Failed to load jobs.</p>';
    }
}

function openApplyModal(id, title) {
    document.getElementById('apply-job-id').value = id;
    document.getElementById('apply-job-title').innerText = `Apply for ${title}`;
    document.getElementById('applyModal').classList.remove('hidden');
}

async function handleApply(e) {
    e.preventDefault();
    const jobId = document.getElementById('apply-job-id').value;
    const fileInput = document.getElementById('resume-pdf');
    const btn = document.getElementById('btn-apply');

    if (fileInput.files.length === 0) return;

    const formData = new FormData();
    formData.append('job_id', jobId);
    formData.append('resume_pdf', fileInput.files[0]);

    btn.innerHTML = '<div class="loader"></div> AI is analyzing your resume...';
    btn.disabled = true;

    try {
        const data = await apiCall('/applications/apply', {
            method: 'POST',
            body: formData
        });
        
        document.getElementById('applyModal').classList.add('hidden');
        document.getElementById('apply-form').reset();
        
        if(data) {
            alert(`Application submitted! Your AI Resume Score is ${data.resume_score}%`);
        }
    } catch (err) {
        // Error shown by api.js
    } finally {
        btn.innerHTML = 'Submit Application';
        btn.disabled = false;
    }
}
