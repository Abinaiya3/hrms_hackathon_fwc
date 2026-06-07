// interview.js

let currentInterviewId = null;
let countdownTimers = {};   // store setInterval handles so we can clear them

// ── Load interviews list ───────────────────────────────────────────────────────

async function loadMyInterviews() {
    const container = document.getElementById('interviews-container');
    try {
        const interviews = await apiCall('/candidate/interviews');
        if (!interviews || interviews.length === 0) {
            container.innerHTML = `
                <div class="text-center" style="grid-column: 1/-1; padding: 3rem 0;">
                    <div style="font-size: 3rem; margin-bottom: 1rem;">📋</div>
                    <h3>No Interviews Scheduled Yet</h3>
                    <p style="color: var(--text-secondary); margin-top: 0.5rem;">
                        Once an HR shortlists your application, they will schedule an interview for you.
                    </p>
                </div>`;
            return;
        }

        container.innerHTML = interviews.map(iv => buildInterviewCard(iv)).join('');

        // Start live countdowns for each pending interview
        interviews.forEach(iv => {
            if (iv.status !== 'Completed') {
                startCountdown(iv);
            }
        });

    } catch (e) {
        container.innerHTML = `<p class="text-center" style="color: var(--danger); grid-column: 1/-1;">Failed to load interviews.</p>`;
    }
}

// ── Build interview card HTML ─────────────────────────────────────────────────

function buildInterviewCard(iv) {
    const { interview_id, job_title, interview_date, interview_time, status } = iv;

    const scheduledDateTime = new Date(`${interview_date}T${interview_time}:00`);
    const displayDate = scheduledDateTime.toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
    const displayTime = scheduledDateTime.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true });

    const isCompleted = status === 'Completed';

    const statusColor = isCompleted ? '#22c55e' : '#f59e0b';
    const statusIcon  = isCompleted ? '✅' : '🕐';

    return `
    <div class="card interview-card" id="card-${interview_id}">
        <div class="flex-between mb-2">
            <h3 style="margin: 0;">${job_title}</h3>
            <span style="color: ${statusColor}; font-weight: 600; font-size: 0.85rem;">${statusIcon} ${status}</span>
        </div>

        <div class="schedule-badge">
            📅 ${displayDate}
        </div>
        <div class="schedule-badge" style="margin-left: 0.5rem; background: rgba(245, 158, 11, 0.12); border-color: rgba(245, 158, 11, 0.3);">
            🕐 ${displayTime}
        </div>

        <div id="countdown-${interview_id}" class="countdown" style="margin-top: 0.75rem;"></div>

        ${isCompleted
            ? `<button class="btn btn-outline" style="width: 100%; opacity: 0.5; cursor: not-allowed;" disabled>Interview Completed</button>`
            : `<button id="btn-start-${interview_id}"
                    class="btn btn-success"
                    style="width: 100%;"
                    disabled
                    onclick="beginInterview(${interview_id}, '${job_title}', '${interview_date}', '${interview_time}')">
                    🎙️ Start Interview
               </button>`
        }
    </div>`;
}

// ── Countdown timer & enable logic ───────────────────────────────────────────

function startCountdown(iv) {
    const { interview_id, interview_date, interview_time } = iv;
    const scheduledDateTime = new Date(`${interview_date}T${interview_time}:00`);

    function tick() {
        const now = new Date();
        const diff = scheduledDateTime - now;  // ms remaining
        const countdownEl  = document.getElementById(`countdown-${interview_id}`);
        const startBtn     = document.getElementById(`btn-start-${interview_id}`);

        if (!countdownEl || !startBtn) {
            clearInterval(countdownTimers[interview_id]);
            return;
        }

        if (diff <= 0) {
            // Interview time has arrived — enable button
            countdownEl.textContent = '🟢 Interview is live now!';
            countdownEl.classList.add('live');
            startBtn.disabled = false;
            clearInterval(countdownTimers[interview_id]);
            return;
        }

        // Show human-friendly countdown
        const totalSeconds = Math.floor(diff / 1000);
        const days    = Math.floor(totalSeconds / 86400);
        const hours   = Math.floor((totalSeconds % 86400) / 3600);
        const minutes = Math.floor((totalSeconds % 3600) / 60);
        const seconds = totalSeconds % 60;

        let parts = [];
        if (days)    parts.push(`${days}d`);
        if (hours)   parts.push(`${hours}h`);
        if (minutes) parts.push(`${minutes}m`);
        parts.push(`${seconds}s`);

        countdownEl.textContent = `⏳ Starts in ${parts.join(' ')}`;
    }

    tick();  // run immediately
    countdownTimers[interview_id] = setInterval(tick, 1000);
}

// ── Start interview (enter chat) ──────────────────────────────────────────────

async function beginInterview(interviewId, jobTitle, interviewDate, interviewTime) {
    const btn = document.getElementById(`btn-start-${interviewId}`);
    btn.innerHTML = '<div class="loader"></div> Connecting...';
    btn.disabled = true;

    try {
        const response = await apiCall(`/interview/start?interview_id=${interviewId}`, { method: 'POST' });

        if (response) {
            currentInterviewId = interviewId;

            // Switch views
            document.getElementById('interviews-section').style.display = 'none';
            document.getElementById('chat-section').style.display = 'block';
            document.getElementById('chat-job-title').innerText = `Interview: ${jobTitle}`;

            // Enter fullscreen
            const el = document.documentElement;
            if (el.requestFullscreen) el.requestFullscreen();
            else if (el.webkitRequestFullscreen) el.webkitRequestFullscreen();
            else if (el.mozRequestFullScreen) el.mozRequestFullScreen();
            else if (el.msRequestFullscreen) el.msRequestFullscreen();

            const scheduledDateTime = new Date(`${interviewDate}T${interviewTime}:00`);

            document.getElementById('chat-subtitle').innerText =
                `Scheduled for ${scheduledDateTime.toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })}`;

            if (response.status === 'Completed' || response.message === 'Interview completed') {
                addMessage('ai', 'This interview is already completed. Thank you for your time!', null);
                document.getElementById('chat-input-text').disabled = true;
                document.getElementById('btn-send').disabled = true;
            } else {
                addMessage('ai', response.question, response.step);
            }
        }
    } catch (e) {
        btn.innerHTML = '🎙️ Start Interview';
        // Re-enable only if still in time
        const scheduledDateTime = new Date(`${interviewDate}T${interviewTime}:00`);
        if (new Date() >= scheduledDateTime) {
            btn.disabled = false;
        }
    }
}

// ── Exit chat ─────────────────────────────────────────────────────────────────

function exitChat() {
    currentInterviewId = null;

    // Exit fullscreen
    if (document.exitFullscreen) document.exitFullscreen();
    else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
    else if (document.mozCancelFullScreen) document.mozCancelFullScreen();
    else if (document.msExitFullscreen) document.msExitFullscreen();

    document.getElementById('chat-section').style.display = 'none';
    document.getElementById('interviews-section').style.display = 'block';
    document.getElementById('chat-messages').innerHTML = '';
    loadMyInterviews();
}

// ── Send answer ───────────────────────────────────────────────────────────────

async function sendAnswer(e) {
    e.preventDefault();
    if (!currentInterviewId) return;

    const input = document.getElementById('chat-input-text');
    const answer = input.value.trim();
    if (!answer) return;

    addMessage('user', answer, null);
    input.value = '';

    const btn = document.getElementById('btn-send');
    input.disabled = true;
    btn.disabled = true;
    btn.innerHTML = '<div class="loader"></div>';

    try {
        const response = await apiCall(`/interview/answer?interview_id=${currentInterviewId}`, {
            method: 'POST',
            body: JSON.stringify({ answer: answer })
        });

        if (response) {
            if (response.evaluation_generated) {
                addMessage('ai', '✅ Thank you! Your interview is now complete. The HR team will review your responses and get back to you shortly.', null);
                input.disabled = true;
                input.placeholder = 'Interview completed';
                btn.style.display = 'none';
            } else {
                addMessage('ai', response.question, response.step);
                input.disabled = false;
                btn.disabled = false;
                btn.innerHTML = 'Send';
                input.focus();
            }
        }
    } catch (err) {
        input.disabled = false;
        btn.disabled = false;
        btn.innerHTML = 'Send';
    }
}

// ── Add chat message ──────────────────────────────────────────────────────────

function addMessage(sender, text, step) {
    const chat = document.getElementById('chat-messages');
    const div = document.createElement('div');
    div.className = `message ${sender}`;

    let stepHtml = '';
    if (step) {
        stepHtml = `<div class="step-indicator">Question ${step}/7</div>`;
    }

    div.innerHTML = `${stepHtml}<div>${text}</div>`;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
}
