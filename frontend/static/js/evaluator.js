/**
 * Evaluator JS: Handles the real-time iterative evaluation panel.
 * Displays rationales for AI questions and feedback on user answers.
 */
window.Evaluator = {
    panel: document.getElementById('evalPanel'),

    update(data) {
        if (!this.panel) return;
        this.panel.style.display = 'flex';
        
        // Remove individual turn loading if it exists
        const oldLoading = document.getElementById('evalLoading');
        if (oldLoading) oldLoading.remove();
        
        const turnDiv = document.createElement('div');
        turnDiv.className = 'eval-card glass-panel fade-in';
        
        turnDiv.innerHTML = `
            <div class="eval-header">Question & Answer Evaluation</div>
            
            ${data.answer_feedback ? `
                <div class="eval-section">
                    <h4><span class="icon">📝</span> Response Analysis</h4>
                    <p>${data.answer_feedback}</p>
                </div>
            ` : ''}

            <div class="eval-section">
                <h4><span class="icon">🎯</span> Question Rationale</h4>
                <p>${data.question_rationale || 'Tailoring question based on resume context.'}</p>
            </div>

            ${data.evaluation ? `
                <div class="eval-metrics">
                    <div class="small-badge">Tech: ${data.evaluation.Technical_Score}</div>
                    <div class="small-badge">Clarity: ${data.evaluation.Communication_Clarity}</div>
                </div>
            ` : ''}
        `;

        this.panel.appendChild(turnDiv);
        this.panel.scrollTop = this.panel.scrollHeight;
    },

    showLoading() {
        if (!this.panel) return;
        const loadingDiv = document.createElement('div');
        loadingDiv.id = 'evalLoading';
        loadingDiv.className = 'eval-card glass-panel fade-in';
        loadingDiv.innerHTML = `
            <div class="eval-header">Evaluating...</div>
            <p style="color: var(--text-muted);">Analyzing your response and preparing the next question rationale...</p>
        `;
        this.panel.appendChild(loadingDiv);
        this.panel.scrollTop = this.panel.scrollHeight;
    },

    clear() {
        if (this.panel) {
            this.panel.innerHTML = '<h3>Real-time Evaluation</h3>';
        }
    }
};
