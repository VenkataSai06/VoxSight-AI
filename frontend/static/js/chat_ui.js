// Chat UI / Context DOM Logic
window.ChatUI = {
    chatBox: document.getElementById('chatBox'),
    techScore: document.getElementById('techScore'),
    clarityVal: document.getElementById('clarityVal'),
    confVal: document.getElementById('confVal'),
    weaknessVal: document.getElementById('weaknessVal'),
    suggestionVal: document.getElementById('suggestionVal'),
    suggestedAnsBox: document.getElementById('suggestedAnsBox'),
    resumeStatus: document.getElementById('resumeStatus'),
    skillsSection: document.getElementById('skillsSection'),
    skillsList: document.getElementById('skillsList'),
    startBtn: document.getElementById('startInterviewBtn'),
    endBtn: document.getElementById('endSessionBtn'),
    skillGapBtn: document.getElementById('skillGapBtn'),
    isSessionActive: false,

    addMessage(role, text, id=null) {
        if (!this.isSessionActive && role !== 'system') return; // Only allow critical system messages if session ended
        
        const div = document.createElement('div');
        div.className = `message ${role}`;
        if(id) div.id = id;
        
        div.innerHTML = `
            <div class="avatar">${role === 'user' ? '👤' : '🤖'}</div>
            <div class="content">${text}</div>
        `;
        this.chatBox.appendChild(div);
        this.chatBox.scrollTop = this.chatBox.scrollHeight;
    },

    updateEval(metrics) {
        // Real-time evaluation panel removed as per user request.
        // Evaluations are now only shown in the final report.
    },

    async resetUI() {
        this.chatBox.innerHTML = '';
        if (window.Evaluator) window.Evaluator.clear();
        this.techScore.innerText = '--';
        document.getElementById('emotionVal').innerText = 'None';
        document.getElementById('poseVal').innerText = 'None';
        const eyeVal = document.getElementById('eyeVal');
        if(eyeVal) eyeVal.innerText = 'None';
        this.endBtn.style.display = 'none';
        document.getElementById('logoLink').classList.remove('disabled');
        
        const indicatorBtn = document.getElementById('recordingIndicator');

        if(indicatorBtn) indicatorBtn.disabled = true;
    }
};

document.getElementById('resumeInput').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    ChatUI.resumeStatus.innerText = 'Uploading...';
    
    const formData = new FormData();
    formData.append('resume', file);
    
    try {
        const res = await fetch('/api/upload_resume', { method: 'POST', body: formData });
        const data = await res.json();
        ChatUI.resumeStatus.innerText = `Context loaded.`;
        
        // Show Skills
        if (data.skills && data.skills.length > 0) {
            ChatUI.skillsSection.style.display = 'block';
            ChatUI.skillsList.innerHTML = '';
            data.skills.forEach(skill => {
                const span = document.createElement('div');
                span.className = 'skill-pill';
                span.innerText = skill;
                ChatUI.skillsList.appendChild(span);
            });
        }
        
        ChatUI.startBtn.disabled = false;
        if(ChatUI.skillGapBtn) ChatUI.skillGapBtn.disabled = false;
    } catch(err) {
        ChatUI.resumeStatus.innerText = 'Upload failed!';
    }
});

document.getElementById('skillGapBtn').addEventListener('click', () => {
    window.location.href = '/skill_gap';
});

document.getElementById('startInterviewBtn').addEventListener('click', async () => {
    ChatUI.isSessionActive = true;
    ChatUI.startBtn.disabled = true;
    ChatUI.endBtn.style.display = 'block';
    
    const aboutBtn = document.getElementById('logoLink');
    if(aboutBtn) aboutBtn.classList.add('disabled');
    
    const indicatorBtn = document.getElementById('recordingIndicator');

    if(indicatorBtn) indicatorBtn.disabled = false;
    
    ChatUI.addMessage('system', 'Initializing interview based on your resume...', 'sysTyping');
    
    try {
        const res = await fetch('/api/start_interview', { method: 'POST' });
        const data = await res.json();
        
        document.getElementById('sysTyping').remove();
        
        if (data.error) {
            ChatUI.addMessage('system', 'Error: ' + data.error);
            return;
        }
        
        ChatUI.addMessage('system', data.ai_text);
        
        // Real-time Evaluation Panel Update
        if (window.Evaluator) {
            window.Evaluator.update(data);
        }

        // Play TTS
        const ttsPlayer = document.getElementById('ttsPlayer');
        if (data.audio_file && ttsPlayer) {
            ttsPlayer.src = `/api/get_audio/${data.audio_file}`;
            ttsPlayer.play();
        }

        // Start modules
        if(window.WebcamController) window.WebcamController.start();
        if(window.VoiceController) window.VoiceController.startListening();

    } catch (err) {
        console.error(err);
        ChatUI.addMessage('system', 'System Error starting interview.');
    }
});

document.getElementById('endSessionBtn').addEventListener('click', async () => {
    ChatUI.isSessionActive = false; // Kill logic immediately
    ChatUI.chatBox.innerHTML = '';  // Clear transcript session
    
    // Stop AV assets immediately
    if (window.WebcamController) window.WebcamController.stop();
    if (window.VoiceController) window.VoiceController.stop();
    if (window.Evaluator) window.Evaluator.clear();
    document.getElementById('emotionVal').innerText = '';
    document.getElementById('poseVal').innerText = '';
    const eyeVal = document.getElementById('eyeVal');
    if(eyeVal) eyeVal.innerText = '';
    
    // Show loading overlay immediately for a quick feel
    const loadingOverlay = document.getElementById('loadingOverlay');
    loadingOverlay.style.display = 'flex';
    
    try {
        const res = await fetch('/api/end_session', { method: 'POST' });
        const data = await res.json();
        
        loadingOverlay.style.display = 'none'; // Hide when data arrives
        
        if (data.error) {
            alert(data.error);
            return;
        }

        renderResults(data);
    } catch (err) {
        loadingOverlay.style.display = 'none';
        console.error(err);
        alert("Failed to generate report. Please try again.");
    }
});

function renderResults(data) {
    const dashboard = document.getElementById('resultsDashboard');
    dashboard.style.display = 'flex';

    // Summary & Growth
    document.getElementById('finalSummaryText').innerText = data.summary;
    document.getElementById('fillerCount').innerText = data.filler_count_raw;

    const growthList = document.getElementById('growthList');
    growthList.innerHTML = '';
    data.growth_areas.forEach(item => {
        const li = document.createElement('li');
        li.innerText = item;
        growthList.appendChild(li);
    });

    // Radar Chart
    const ctx = document.getElementById('performanceChart').getContext('2d');
    new Chart(ctx, {
        type: 'radar',
        data: {
                labels: ['Technical', 'Communication', 'Confidence', 'Body Language', 'Eye Contact', 'Filler Words Score'],
                datasets: [{
                    label: 'Score',
                    data: [
                        data.technical_score,
                        data.communication_score,
                        data.confidence_score,
                        data.body_language_score,
                        data.eye_contact_score,
                        data.filler_words_score
                    ],
                backgroundColor: 'rgba(99, 102, 241, 0.2)',
                borderColor: '#6366f1',
                pointBackgroundColor: '#6366f1',
                borderWidth: 2
            }]
        },
        options: {
            scales: {
                r: {
                    angleLines: { color: 'rgba(255,255,255,0.1)' },
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    pointLabels: { color: '#94a3b8', font: { size: 12 } },
                    ticks: { display: false, stepSize: 20 },
                    max: 100,
                    beginAtZero: true
                }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });

    renderProgressBars(data);
}

function renderProgressBars(data) {
    const container = document.getElementById('progressBars');
    container.innerHTML = '';

    const metrics = [
        { label: 'Technical Proficiency', val: data.technical_score },
        { label: 'Communication Clarity', val: data.communication_score },
        { label: 'Confidence Level', val: data.confidence_score },
        { label: 'Body Language', val: data.body_language_score },
        { label: 'Eye Contact', val: data.eye_contact_score },
        { label: 'Speech Fluency', val: data.filler_words_score }
    ];

    metrics.forEach(m => {
        const item = document.createElement('div');
        item.className = 'progress-item';
        item.innerHTML = `
            <div class="progress-label">
                <span>${m.label}</span>
                <span>${m.val}%</span>
            </div>
            <div class="progress-bar-bg">
                <div class="progress-bar-fill" style="width: 0%"></div>
            </div>
        `;
        container.appendChild(item);
        
        // Animate bar
        setTimeout(() => {
            item.querySelector('.progress-bar-fill').style.width = `${m.val}%`;
        }, 100);
    });
}

document.getElementById('closeReportBtn').onclick = () => {
    document.getElementById('resultsDashboard').style.display = 'none';
};

// State Restoration on Page Load
document.addEventListener('DOMContentLoaded', async () => {
    try {
        const res = await fetch('/api/session_status');
        const data = await res.json();
        
        if (data.has_resume) {
            ChatUI.resumeStatus.innerText = 'Context loaded.';
            
            // Restore Skills Sidebar
            if (data.skills && data.skills.length > 0) {
                ChatUI.skillsSection.style.display = 'block';
                ChatUI.skillsList.innerHTML = '';
                data.skills.forEach(skill => {
                    const span = document.createElement('div');
                    span.className = 'skill-pill';
                    span.innerText = skill;
                    ChatUI.skillsList.appendChild(span);
                });
            }
            
            // Enable Buttons
            ChatUI.startBtn.disabled = false;
            if (ChatUI.skillGapBtn) ChatUI.skillGapBtn.disabled = false;
        }
    } catch (err) {
        console.warn('Session restoration failed:', err);
    }
});

document.getElementById('resetSystemBtn').addEventListener('click', async () => {
    if (confirm("Are you sure you want to clear all data and reset the session?")) {
        try {
            await fetch('/api/reset_session', { method: 'POST' });
            location.reload();
        } catch (err) {
            console.error('Reset failed:', err);
            alert("Failed to reset session.");
        }
    }
});
