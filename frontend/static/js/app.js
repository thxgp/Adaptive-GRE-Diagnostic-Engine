/**
 * Adaptive Diagnostic Engine - Frontend Controller
 * With Clerk Authentication
 */

const state = {
    sessionId: null,
    studentName: 'Student',
    currentQuestion: null,
    questionNumber: 0,
    totalQuestions: 10,
    abilityHistory: [0.5],
    responses: [],
    isComplete: false,
    selectedOption: null,
    loading: false,
    authToken: null,
    user: null,
};

// DOM Elements
let screens = {};
let el = {};

function initElements() {
    screens = {
        welcome: document.getElementById('welcome-screen'),
        history: document.getElementById('history-screen'),
        question: document.getElementById('question-screen'),
        results: document.getElementById('results-screen'),
        plan: document.getElementById('plan-screen'),
        feedback: document.getElementById('feedback-overlay')
    };

    el = {
        // Auth elements
        authHeader: document.getElementById('main-header'),
        userGreeting: document.getElementById('user-greeting'),
        historyBtn: document.getElementById('history-btn'),
        signoutBtn: document.getElementById('signout-btn'),
        signinBtn: document.getElementById('signin-btn'),
        signupBtn: document.getElementById('signup-btn'),
        signinLink: document.getElementById('signin-link'),
        signinLinkBtn: document.getElementById('signin-link-btn'),
        startSection: document.getElementById('start-section'),
        appContainer: document.getElementById('app'),
        guestNameModal: document.getElementById('guest-name-modal'),
        signupPromptModal: document.getElementById('signup-prompt-modal'),
        signupPromptGuest: document.getElementById('signup-prompt-guest'),
        signupPromptSignup: document.getElementById('signup-prompt-signup'),
        modalCancel: document.getElementById('modal-cancel'),
        modalStart: document.getElementById('modal-start'),
        exitAssessment: document.getElementById('exit-assessment'),
        // History elements
        backToWelcome: document.getElementById('back-to-welcome'),
        clearIncompleteBtn: document.getElementById('clear-incomplete-btn'),
        historyLoading: document.getElementById('history-loading'),
        historyEmpty: document.getElementById('history-empty'),
        historyList: document.getElementById('history-list'),
        startFirstTest: document.getElementById('start-first-test'),
        // Existing elements
        nameInput: document.getElementById('student-name'),
        startBtn: document.getElementById('start-btn'),
        progressText: document.getElementById('progress-text'),
        progressFill: document.getElementById('progress-fill'),
        currentAbility: document.getElementById('current-ability'),
        topicBadge: document.getElementById('topic-badge'),
        difficultyBadge: document.getElementById('difficulty-badge'),
        questionText: document.getElementById('question-text'),
        optionsGrid: document.getElementById('options-grid'),
        submitBtn: document.getElementById('submit-btn'),
        nextBtn: document.getElementById('next-btn'),
        feedbackTitle: document.getElementById('feedback-title'),
        feedbackIcon: document.getElementById('feedback-icon'),
        correctAnswerText: document.getElementById('correct-answer-text'),
        explanationText: document.getElementById('explanation-text'),
        abilityBefore: document.getElementById('ability-before'),
        abilityAfter: document.getElementById('ability-after'),
        abilityTrend: document.getElementById('ability-trend'),
        finalScore: document.getElementById('final-score'),
        finalAbility: document.getElementById('final-ability'),
        topicBreakdown: document.getElementById('topic-breakdown'),
        generatePlanBtn: document.getElementById('generate-plan-btn'),
        viewPlanBtn: document.getElementById('view-plan-btn'),
        planLoading: document.getElementById('plan-loading'),
        planContent: document.getElementById('plan-content'),
        planSummary: document.getElementById('plan-summary'),
        weakTopicsList: document.getElementById('weak-topics-list'),
        planSteps: document.getElementById('plan-steps'),
        planEncouragement: document.getElementById('plan-encouragement'),
        restartBtn: document.getElementById('restart-btn'),
        backToResults: document.getElementById('back-to-results'),
        canvas: document.getElementById('ability-chart'),
        // Auth group references
        loggedOutUi: document.getElementById('logged-out-ui'),
    };
    
    console.log('DOM Elements initialized');
}

// --- Clerk Authentication ---

async function initClerk() {
    // Wait for Clerk to be ready (retry a few times)
    let attempts = 0;
    const maxAttempts = 10;
    
    while (typeof Clerk === 'undefined' && attempts < maxAttempts) {
        await new Promise(resolve => setTimeout(resolve, 300));
        attempts++;
    }
    
    if (typeof Clerk === 'undefined') {
        console.warn('Clerk not available after', maxAttempts, 'attempts, running in guest mode');
        showGuestMode();
        return;
    }

    try {
        await Clerk.load();
        
        if (Clerk.user) {
            await handleSignedIn();
        } else {
            showAuthButtons();
        }

        // Listen for auth state changes
        Clerk.addListener(async ({ user }) => {
            if (user) {
                await handleSignedIn();
            } else {
                handleSignedOut();
            }
        });
    } catch (err) {
        console.error('Clerk init error:', err);
        showGuestMode();
    }
}

function handleSignedIn() {
    state.user = Clerk.user;
    
    // Get session token for API calls
    try {
        Clerk.session.getToken().then(token => {
            state.authToken = token;
        });
    } catch (e) {
        console.warn('Could not get auth token:', e);
    }
    
    // Update UI
    const name = state.user.firstName || state.user.emailAddresses?.[0]?.emailAddress?.split('@')[0] || 'User';
    el.userGreeting.textContent = `Welcome, ${name}!`;
    
    if (el.authHeader) {
        el.authHeader.classList.remove('hidden');
    }
    
    if (el.appContainer) {
        if (el.appContainer) el.appContainer.classList.remove('has-auth-header');
    }
    
    // Pre-fill name input
    if (el.nameInput) {
        el.nameInput.value = state.user.firstName || '';
    }
    
    // UI state adjustments
    if (el.signinBtn) el.signinBtn.classList.add('hidden');
    if (el.signupBtn) el.signupBtn.classList.add('hidden');
    if (el.loggedOutUi) el.loggedOutUi.classList.add('hidden');
    
    const loggedInUi = document.getElementById('logged-in-ui');
    if (loggedInUi) loggedInUi.classList.remove('hidden');
    
    if (el.guestNameModal) el.guestNameModal.classList.add('hidden');
    if (el.signupPromptModal) el.signupPromptModal.classList.add('hidden');
    if (el.signinLink) el.signinLink.classList.add('hidden');
    if (el.startSection) el.startSection.classList.remove('hidden');
}

function handleSignedOut() {
    state.user = null;
    state.authToken = null;
    
    const loggedInUi = document.getElementById('logged-in-ui');
    const loggedOutUi = document.getElementById('logged-out-ui');
    
    if (loggedInUi) loggedInUi.classList.add('hidden');
    if (loggedOutUi) loggedOutUi.classList.remove('hidden');
    
    if (el.appContainer) el.appContainer.classList.remove('has-auth-header');
    showAuthButtons();
}

function showAuthButtons() {
    if (el.signinLink) el.signinLink.classList.add('hidden');
    if (el.startSection) el.startSection.classList.remove('hidden');
}

function showGuestMode() {
    if (el.signinLink) el.signinLink.classList.add('hidden');
    if (el.startSection) el.startSection.classList.remove('hidden');
}

function openSignIn() {
    if (typeof Clerk !== 'undefined') {
        Clerk.openSignIn({
            afterSignInUrl: window.location.href,
            afterSignUpUrl: window.location.href,
            appearance: {
                variables: {
                    colorBackground: '#ffffff',
                    colorText: '#131316',
                    colorInputBackground: '#ffffff',
                    colorInputText: '#131316',
                },
            },
        });
    }
}

function openSignUp() {
    if (typeof Clerk !== 'undefined') {
        Clerk.openSignUp({
            afterSignInUrl: window.location.href,
            afterSignUpUrl: window.location.href,
            appearance: {
                variables: {
                    colorBackground: '#ffffff',
                    colorText: '#131316',
                    colorInputBackground: '#ffffff',
                    colorInputText: '#131316',
                },
            },
        });
    }
}

async function signOut() {
    if (typeof Clerk !== 'undefined') {
        await Clerk.signOut();
    }
    window.location.reload();
}

// --- API Helper ---

function getAuthHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (state.authToken) {
        headers['Authorization'] = `Bearer ${state.authToken}`;
    }
    return headers;
}

// --- Initialization ---

document.addEventListener('DOMContentLoaded', () => {
    initElements();
    
    // Auth buttons
    el.signinBtn?.addEventListener('click', openSignIn);
    el.signupBtn?.addEventListener('click', openSignUp);
    el.signoutBtn?.addEventListener('click', signOut);
    el.historyBtn?.addEventListener('click', showHistory);
    el.backToWelcome?.addEventListener('click', () => showScreen('welcome'));
    el.startFirstTest?.addEventListener('click', () => showScreen('welcome'));
    el.exitAssessment?.addEventListener('click', () => {
        if (confirm('Are you sure you want to exit? Your progress will be lost.')) {
            window.location.reload();
        }
    });
    el.signinLinkBtn?.addEventListener('click', (e) => {
        e.preventDefault();
        openSignIn();
    });
    
    // Existing handlers — Start Assessment
    el.startBtn.addEventListener('click', () => {
        if (state.user) {
            // Signed in: go straight to assessment
            startAssessment();
        } else {
            // Not signed in: show signup prompt modal
            el.signupPromptModal.classList.remove('hidden');
        }
    });

    // Signup prompt modal actions
    el.signupPromptGuest?.addEventListener('click', () => {
        el.signupPromptModal.classList.add('hidden');
        el.guestNameModal.classList.remove('hidden');
        el.nameInput.focus();
    });

    el.signupPromptSignup?.addEventListener('click', () => {
        el.signupPromptModal.classList.add('hidden');
        openSignUp();
    });

    // Modal actions
    el.modalCancel?.addEventListener('click', () => {
        el.guestNameModal.classList.add('hidden');
    });

    el.modalStart?.addEventListener('click', () => {
        if (el.nameInput.value.trim()) {
            el.guestNameModal.classList.add('hidden');
            startAssessment();
        } else {
            el.nameInput.style.borderColor = 'var(--incorrect)';
            setTimeout(() => el.nameInput.style.borderColor = '', 2000);
        }
    });

    el.submitBtn.addEventListener('click', submitAnswer);
    el.nextBtn.addEventListener('click', loadNextQuestion);
    el.generatePlanBtn.addEventListener('click', generateStudyPlan);
    el.restartBtn.addEventListener('click', () => window.location.reload());
    
    el.backToResults?.addEventListener('click', () => {
        showScreen('results');
    });

    el.viewPlanBtn?.addEventListener('click', () => {
        showScreen('plan');
    });

    el.clearIncompleteBtn?.addEventListener('click', async () => {
        if (!confirm('Remove all incomplete sessions? This cannot be undone.')) return;
        try {
            el.clearIncompleteBtn.disabled = true;
            el.clearIncompleteBtn.textContent = 'Clearing\u2026';
            const headers = { 'Content-Type': 'application/json' };
            if (state.authToken) headers['Authorization'] = `Bearer ${state.authToken}`;
            const res = await fetch('/api/user/sessions/incomplete', { method: 'DELETE', headers });
            if (!res.ok) throw new Error('Failed to clear');
            const data = await res.json();
            console.log(`Cleared ${data.deleted_count} incomplete sessions`);
            el.clearIncompleteBtn.disabled = false;
            el.clearIncompleteBtn.textContent = 'Clear Incomplete';
            showHistory();
        } catch (err) {
            console.error('Failed to clear incomplete sessions:', err);
            el.clearIncompleteBtn.disabled = false;
            el.clearIncompleteBtn.textContent = 'Clear Incomplete';
            alert('Failed to clear sessions. Please try again.');
        }
    });
    
    // Allow enter key on name input
    el.nameInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            if (state.user || el.nameInput.value.trim()) {
                el.guestNameModal?.classList.add('hidden');
                startAssessment();
            }
        }
    });

    // Initialize Clerk
    initClerk();
});

// --- History ---

async function showHistory() {
    showScreen('history');
    el.historyLoading.classList.remove('hidden');
    el.historyEmpty.classList.add('hidden');
    el.historyList.classList.add('hidden');

    try {
        // Refresh token before API call
        if (typeof Clerk !== 'undefined' && Clerk.session) {
            state.authToken = await Clerk.session.getToken();
        }

        const response = await fetch('/api/user/history', {
            headers: getAuthHeaders()
        });

        if (!response.ok) {
            if (response.status === 401) {
                alert('Please sign in to view your history');
                showScreen('welcome');
                return;
            }
            throw new Error('Failed to load history');
        }

        const data = await response.json();
        el.historyLoading.classList.add('hidden');

        if (data.sessions.length === 0) {
            el.historyEmpty.classList.remove('hidden');
        } else {
            renderHistory(data.sessions);
            el.historyList.classList.remove('hidden');
        }
    } catch (err) {
        console.error('History error:', err);
        el.historyLoading.classList.add('hidden');
        el.historyEmpty.classList.remove('hidden');
    }
}

function renderHistory(sessions) {
    el.historyList.innerHTML = '';
    
    const hasIncomplete = sessions.some(s => !s.is_complete);
    if (el.clearIncompleteBtn) {
        el.clearIncompleteBtn.classList.toggle('hidden', !hasIncomplete);
    }

    sessions.forEach(session => {
        const date = new Date(session.created_at);
        const dateStr = date.toLocaleDateString('en-US', { 
            month: 'short', day: 'numeric', year: 'numeric',
            hour: '2-digit', minute: '2-digit'
        });
        
        const accuracy = session.total_questions > 0 
            ? Math.round((session.correct_answers / session.total_questions) * 100)
            : 0;
        
        const statusClass = session.is_complete ? 'complete' : 'incomplete';
        const statusText = session.is_complete ? 'Completed' : 'In Progress';
        
        const card = document.createElement('div');
        card.className = 'history-card card';
        card.innerHTML = `
            <div class="history-card-header">
                <span class="history-date">${dateStr}</span>
                <span class="history-status ${statusClass}">${statusText}</span>
            </div>
            <div class="history-stats">
                <div class="history-stat">
                    <span class="stat-value">${session.correct_answers}/${session.total_questions}</span>
                    <span class="stat-label">Score</span>
                </div>
                <div class="history-stat">
                    <span class="stat-value">${accuracy}%</span>
                    <span class="stat-label">Accuracy</span>
                </div>
                <div class="history-stat">
                    <span class="stat-value">${session.final_ability.toFixed(2)}</span>
                    <span class="stat-label">Ability</span>
                </div>
            </div>
        `;
        el.historyList.appendChild(card);
    });
}

// --- Core Actions ---

async function startAssessment() {
    console.log('Starting assessment...');
    const name = el.nameInput.value.trim() || state.user?.firstName || state.user?.username || 'Student';
    state.studentName = name;
    
    // Refresh token before starting session if user is signed in
    if (typeof Clerk !== 'undefined' && Clerk.session) {
        try {
            state.authToken = await Clerk.session.getToken();
        } catch (e) {
            console.warn('Could not refresh token before session start:', e);
        }
    }

    setLoading(true);

    try {
        console.log('Sending start-session request for:', name);
        const response = await fetch('/api/start-session', {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({ student_name: name })
        });

        if (!response.ok) {
            const errorText = await response.text();
            console.error('Start session error:', response.status, errorText);
            throw new Error(`Failed to start session: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Session started successfully:', data);

        state.sessionId = data.session_id;
        state.totalQuestions = data.total_questions;
        updateStateFromQuestion(data);
        showScreen('question');
    } catch (err) {
        console.error('Caught error in startAssessment:', err);
        alert('Error starting assessment. Check console for details.');
    } finally {
        setLoading(false);
    }
}

async function submitAnswer() {
    if (!state.selectedOption) return;
    setLoading(true);

    try {
        const response = await fetch('/api/submit-answer', {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify({
                session_id: state.sessionId,
                question_id: state.currentQuestion.id,
                selected_answer: state.selectedOption
            })
        });

        if (!response.ok) throw new Error('Failed to submit answer');
        const data = await response.json();
        
        state.isComplete = data.is_complete;
        state.abilityHistory.push(data.ability_after);
        showFeedback(data);
    } catch (err) {
        alert('Error submitting answer.');
        console.error(err);
    } finally {
        setLoading(false);
    }
}

async function loadNextQuestion() {
    hideFeedback();
    if (state.isComplete) {
        await showResults();
        return;
    }

    setLoading(true);
    try {
        const response = await fetch(`/api/next-question/${state.sessionId}`, {
            headers: getAuthHeaders()
        });
        if (!response.ok) throw new Error('Failed to load next question');
        const data = await response.json();
        
        updateStateFromQuestion(data);
    } catch (err) {
        alert('Error loading next question.');
        console.error(err);
    } finally {
        setLoading(false);
    }
}

async function showResults() {
    setLoading(true);
    try {
        const response = await fetch(`/api/session/${state.sessionId}`, {
            headers: getAuthHeaders()
        });
        if (!response.ok) throw new Error('Failed to load session results');
        const session = await response.json();

        el.finalScore.textContent = `${session.correct_answers}/${session.total_questions}`;
        el.finalAbility.textContent = session.current_ability.toFixed(2);
        
        renderTopicBreakdown(session.responses);
        showScreen('results');
        // Render chart AFTER screen is visible so canvas has real dimensions
        requestAnimationFrame(() => renderAbilityChart());
    } catch (err) {
        alert('Error loading results.');
        console.error(err);
    } finally {
        setLoading(false);
    }
}

async function generateStudyPlan() {
    el.generatePlanBtn.classList.add('hidden');
    showScreen('plan');
    el.planLoading.classList.remove('hidden');
    el.planContent.classList.add('hidden');

    try {
        const response = await fetch(`/api/study-plan/${state.sessionId}`, {
            headers: getAuthHeaders()
        });
        if (!response.ok) throw new Error('Failed to generate study plan');
        const plan = await response.json();

        renderStudyPlan(plan);
    } catch (err) {
        alert('Error generating study plan.');
        console.error(err);
    }
}

// --- UI Helpers ---

function showScreen(screenId) {
    console.log(`Showing screen: ${screenId}`);
    Object.values(screens).forEach(s => {
        if (s) s.classList.remove('active');
    });
    if (screens[screenId]) {
        screens[screenId].classList.add('active');
    } else {
        console.error(`Screen not found: ${screenId}`);
    }
}

function updateStateFromQuestion(data) {
    console.log('Updating question state:', data);
    if (!data.question) {
        console.error('No question data in response');
        return;
    }
    state.currentQuestion = data.question;
    state.questionNumber = data.question_number;
    state.selectedOption = null;
    
    // Update UI
    el.progressText.textContent = `Question ${state.questionNumber} of ${state.totalQuestions}`;
    el.progressFill.style.width = `${(state.questionNumber / state.totalQuestions) * 100}%`;
    el.currentAbility.textContent = data.current_ability.toFixed(2);
    el.topicBadge.textContent = data.question.topic;
    el.difficultyBadge.textContent = `Difficulty: ${data.question.difficulty.toFixed(2)}`;
    el.questionText.textContent = data.question.question_text;
    
    el.submitBtn.disabled = true;
    
    // Render options
    el.optionsGrid.innerHTML = '';
    data.question.options.forEach((opt, idx) => {
        const letter = String.fromCharCode(65 + idx);
        const card = document.createElement('div');
        card.className = 'option-card';
        card.innerHTML = `
            <div class="option-letter">${letter}</div>
            <div class="option-text">${opt}</div>
        `;
        card.onclick = () => selectOption(opt, card);
        el.optionsGrid.appendChild(card);
    });
}

function selectOption(val, element) {
    state.selectedOption = val;
    document.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
    element.classList.add('selected');
    el.submitBtn.disabled = false;
}

function showFeedback(data) {
    const isCorrect = data.is_correct;
    
    if (screens.feedback) {
        screens.feedback.classList.remove('hidden');
        screens.feedback.classList.remove('correct', 'incorrect');
        screens.feedback.classList.add('active', isCorrect ? 'correct' : 'incorrect');
    }
    
    if (el.feedbackTitle) el.feedbackTitle.textContent = isCorrect ? 'Excellent!' : 'Not quite right';
    if (el.correctAnswerText) el.correctAnswerText.textContent = data.correct_answer;
    if (el.explanationText) el.explanationText.textContent = data.explanation || 'No explanation provided.';
    
    if (el.abilityBefore) el.abilityBefore.textContent = data.ability_before.toFixed(3);
    if (el.abilityAfter) el.abilityAfter.textContent = data.ability_after.toFixed(3);
    
    const diff = data.ability_after - data.ability_before;
    if (el.abilityTrend) {
        el.abilityTrend.textContent = diff >= 0 ? '↑' : '↓';
        el.abilityTrend.className = diff >= 0 ? 'trend-up' : 'trend-down';
    }
    
    if (el.nextBtn) el.nextBtn.textContent = data.is_complete ? 'View Final Results' : 'Next Question';
}

function hideFeedback() {
    if (screens.feedback) {
        screens.feedback.classList.remove('active');
        screens.feedback.classList.add('hidden');
    }
}

function setLoading(isLoading) {
    state.loading = isLoading;
    if (isLoading) {
        document.body.style.cursor = 'wait';
    } else {
        document.body.style.cursor = 'default';
    }
}

function renderTopicBreakdown(responses) {
    const topics = {};
    responses.forEach(r => {
        if (!topics[r.topic]) topics[r.topic] = { correct: 0, total: 0 };
        topics[r.topic].total++;
        if (r.is_correct) topics[r.topic].correct++;
    });

    el.topicBreakdown.innerHTML = '';
    Object.entries(topics).forEach(([name, stats]) => {
        const percent = (stats.correct / stats.total) * 100;
        const row = document.createElement('div');
        row.className = 'topic-row';
        row.innerHTML = `
            <span class="topic-name">${name}</span>
            <div class="topic-bar-bg">
                <div class="topic-bar-fill" style="width: ${percent}%"></div>
            </div>
            <span class="topic-score">${stats.correct}/${stats.total}</span>
        `;
        el.topicBreakdown.appendChild(row);
    });
}

function renderAbilityChart() {
    const ctx = el.canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;
    const rect = el.canvas.parentElement.getBoundingClientRect();
    
    el.canvas.width = rect.width * dpr;
    el.canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);
    el.canvas.style.width = `${rect.width}px`;
    el.canvas.style.height = `${rect.height}px`;

    const data = state.abilityHistory;
    const padding = 20;
    const width = rect.width - padding * 2;
    const height = rect.height - padding * 2;

    ctx.clearRect(0, 0, rect.width, rect.height);

    // Grid lines
    ctx.strokeStyle = 'rgba(238, 238, 238, 0.1)';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
        const y = padding + (height * i / 4);
        ctx.beginPath();
        ctx.moveTo(padding, y);
        ctx.lineTo(padding + width, y);
        ctx.stroke();
    }

    // Line
    ctx.beginPath();
    ctx.strokeStyle = '#00ADB5';
    ctx.lineWidth = 3;
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';

    data.forEach((val, i) => {
        const x = padding + (i / (data.length - 1)) * width;
        const y = padding + (1 - val) * height; // Ability is 0-1
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Area
    ctx.lineTo(padding + width, padding + height);
    ctx.lineTo(padding, padding + height);
    ctx.closePath();
    const grad = ctx.createLinearGradient(0, 0, 0, rect.height);
    grad.addColorStop(0, 'rgba(0, 173, 181, 0.2)');
    grad.addColorStop(1, 'rgba(0, 173, 181, 0)');
    ctx.fillStyle = grad;
    ctx.fill();

    // Points
    data.forEach((val, i) => {
        const x = padding + (i / (data.length - 1)) * width;
        const y = padding + (1 - val) * height;
        ctx.beginPath();
        ctx.fillStyle = '#00ADB5';
        ctx.arc(x, y, 5, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = '#FFFFFF';
        ctx.lineWidth = 2;
        ctx.stroke();
    });
}

function renderStudyPlan(plan) {
    el.planLoading.classList.add('hidden');
    el.planContent.classList.remove('hidden');

    // Swap buttons on results screen: hide Generate, show View
    if (el.generatePlanBtn) el.generatePlanBtn.classList.add('hidden');
    if (el.viewPlanBtn) el.viewPlanBtn.classList.remove('hidden');

    el.planSummary.textContent = plan.summary;
    el.planEncouragement.textContent = plan.encouragement;

    el.weakTopicsList.innerHTML = '';
    plan.weak_topics.forEach(t => {
        const pill = document.createElement('span');
        pill.className = 'badge topic-badge';
        pill.textContent = t;
        el.weakTopicsList.appendChild(pill);
    });

    el.planSteps.innerHTML = '';
    plan.steps.forEach(step => {
        const card = document.createElement('div');
        card.className = 'card step-card';

        const linksHtml = (step.resource_links || []).map(link => `
            <a href="${link.url}" target="_blank" rel="noopener noreferrer" class="resource-link">
                <span class="resource-link-type">${link.type}</span>
                <span class="resource-link-title">${link.title}</span>
                <span class="resource-link-desc">${link.description}</span>
            </a>
        `).join('');

        card.innerHTML = `
            <div class="step-number">${step.step_number}</div>
            <div class="step-info">
                <h4>${step.title}</h4>
                <span class="focus-tag">Focus: ${step.focus_topic}</span>
                <p class="step-desc">${step.description}</p>
                <div class="step-meta">
                    <div class="meta-item">
                        <strong>Resources</strong>
                        <span>${step.resources}</span>
                    </div>
                    <div class="meta-item">
                        <strong>Target Time</strong>
                        <span>${step.estimated_time}</span>
                    </div>
                </div>
                ${linksHtml ? `
                <div class="resource-links-section">
                    <strong class="resource-links-heading">Study Materials</strong>
                    <div class="resource-links-grid">
                        ${linksHtml}
                    </div>
                </div>
                ` : ''}
            </div>
        `;
        el.planSteps.appendChild(card);
    });
}
