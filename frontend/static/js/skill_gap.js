document.addEventListener('DOMContentLoaded', async () => {
    const loadingView = document.getElementById('loadingView');
    const resultsView = document.getElementById('resultsView');
    
    // Helper to add timeout to fetch
    const fetchWithTimeout = async (resource, options = {}) => {
        const { timeout = 120000 } = options; // 2 minute default for skill gap
        const controller = new AbortController();
        const id = setTimeout(() => controller.abort(), timeout);
        const response = await fetch(resource, {
          ...options,
          signal: controller.signal  
        });
        clearTimeout(id);
        return response;
    };

    try {
        const response = await fetchWithTimeout('/api/skill_gap');
        const data = await response.json();
        
        if (data.error) {
            alert("Analysis Error: " + data.error);
            window.location.href = '/';
            return;
        }
        
        // Populate Target Role
        document.getElementById('targetRole').innerText = data.role || "Technical Professional";
        
        // Populate Current Skills
        const currentContainer = document.getElementById('currentSkills');
        currentContainer.innerHTML = '';
        if (data.current_skills && data.current_skills.length > 0) {
            data.current_skills.forEach(skill => {
                const span = document.createElement('span');
                span.className = 'skill-tag';
                span.innerText = skill;
                currentContainer.appendChild(span);
            });
        } else {
            currentContainer.innerHTML = '<p class="text-muted">No specific skills identified yet.</p>';
        }
        
        // Populate Industry Requirements
        const industryContainer = document.getElementById('industryReqs');
        industryContainer.innerHTML = '';
        if (data.industry_requirements && data.industry_requirements.length > 0) {
            data.industry_requirements.forEach(skill => {
                const span = document.createElement('span');
                span.className = 'skill-tag';
                span.innerText = skill;
                industryContainer.appendChild(span);
            });
        }
        
        // Populate Missing Skills
        const missingContainer = document.getElementById('missingSkills');
        missingContainer.innerHTML = '';
        if (data.missing_skills && data.missing_skills.length > 0) {
            data.missing_skills.forEach(skill => {
                const span = document.createElement('span');
                span.className = 'skill-tag missing-skill';
                span.innerText = skill;
                missingContainer.appendChild(span);
            });
        } else {
            missingContainer.innerHTML = '<p style="color: var(--text-muted);">You are well-equipped for this role! No major gaps found.</p>';
        }
        
        // Toggle Views
        loadingView.style.display = 'none';
        resultsView.style.display = 'block';
        
    } catch (err) {
        console.error('Skill Gap Error:', err);
        if (err.name === 'AbortError') {
            alert('The analysis is taking longer than expected. Please ensure Ollama is running and try refreshing.');
        } else {
            alert('Failed to analyze skill gap. Please ensure a resume is uploaded and try again.');
        }
        window.location.href = '/';
    }
});
