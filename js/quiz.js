/**
 * Premium AI Quiz Logic
 * Handles state, AI integration, and UI transitions.
 */

let quizData = null;
let currentIdx = 0;
let userAnswers = [];
let startTime = null;
let timerInterval = null;
let setId = new URLSearchParams(window.location.search).get('set');

// DOM Elements
const activeView = document.getElementById('quiz-active');
const summaryView = document.getElementById('quiz-summary');

document.addEventListener('DOMContentLoaded', () => {
    if (!setId) {
        alert('No study set selected!');
        window.location.href = 'study-sets.html';
        return;
    }
    loadQuiz();
});

async function loadQuiz() {
    try {
        const r = await fetch(`php/api/ai_proxy.php?action=quiz`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ set_id: setId, topic: 'Adaptive Quiz', count: 5 })
        });
        const d = await r.json();
        
        if (d.error) throw new Error(d.error);
        
        quizData = d;
        document.getElementById('subject-label').textContent = d.title || 'Study Session';
        startQuiz();
    } catch (err) {
        console.error(err);
        alert('Failed to load quiz. Make sure the AI backend is connected.');
        window.location.href = 'study-sets.html';
    }
}

function startQuiz() {
    currentIdx = 0;
    userAnswers = [];
    startTime = Date.now();
    startTimer();
    renderQuestion();
    renderKnowledgeMap();
}

function startTimer() {
    timerInterval = setInterval(() => {
        const elapsed = Math.floor((Date.now() - startTime) / 1000);
        const m = Math.floor(elapsed / 60).toString().padStart(2, '0');
        const s = (elapsed % 60).toString().padStart(2, '0');
        document.getElementById('timer-val').textContent = `${m}:${s}`;
    }, 1000);
}

function renderQuestion() {
    const q = quizData.questions[currentIdx];
    const total = quizData.questions.length;
    
    // Update labels
    document.getElementById('question-count').textContent = `Question ${currentIdx + 1} of ${total}`;
    document.getElementById('q-text').textContent = q.question;
    
    // Progress bar
    const progress = ((currentIdx + 1) / total) * 100;
    document.getElementById('progress-bar').style.width = `${progress}%`;
    
    // Options
    const container = document.getElementById('options-container');
    container.innerHTML = '';
    
    q.options.forEach((opt, i) => {
        const char = String.fromCharCode(65 + i); // A, B, C...
        const btn = document.createElement('div');
        btn.className = 'option-btn animate-fade';
        btn.style.animationDelay = `${i * 0.1}s`;
        btn.innerHTML = `
            <div class="option-label">${char}</div>
            <div class="option-content">${opt}</div>
        `;
        btn.onclick = () => selectOption(btn, opt);
        container.appendChild(btn);
    });

    // Hint
    const hintBox = document.getElementById('ai-hint-box');
    if (q.hint) {
        hintBox.style.display = 'flex';
        document.getElementById('hint-text').textContent = "Click to reveal a personalized tip from Aegis...";
        document.getElementById('hint-text').classList.remove('revealed');
    } else {
        hintBox.style.display = 'none';
    }

    // Disable Next
    document.getElementById('next-btn').disabled = true;
    
    // Update Knowledge Map
    renderKnowledgeMap();
}

function renderKnowledgeMap() {
    const km = document.getElementById('knowledge-map');
    km.innerHTML = '';
    
    // We mock topics based on questions if not provided
    const topics = quizData.topics || quizData.questions.map((q, i) => ({
        name: q.topic || `Concept ${i + 1}`,
        status: i < currentIdx ? 'Mastered' : (i === currentIdx ? 'In Progress' : 'Upcoming')
    }));

    topics.forEach((t, i) => {
        const item = document.createElement('div');
        item.className = `km-item ${t.status === 'Mastered' ? 'completed' : (t.status === 'In Progress' ? 'active' : '')}`;
        item.innerHTML = `
            <div class="km-icon">${t.status === 'Mastered' ? '✓' : (i + 1)}</div>
            <div class="km-info">
                <div class="km-name">${t.name}</div>
                <div class="km-status">${t.status}</div>
            </div>
        `;
        km.appendChild(item);
    });
}

function selectOption(btn, opt) {
    const q = quizData.questions[currentIdx];
    
    // Deselect others
    document.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected', 'correct', 'wrong'));
    
    btn.classList.add('selected');
    userAnswers[currentIdx] = opt;
    document.getElementById('next-btn').disabled = false;

    // Optional: Immediate feedback
    /*
    if (opt === q.answer) {
        btn.classList.add('correct');
    } else {
        btn.classList.add('wrong');
    }
    */
}

function revealHint() {
    const q = quizData.questions[currentIdx];
    const text = document.getElementById('hint-text');
    text.textContent = q.hint;
    text.classList.add('revealed');
}

function skipQuestion() {
    userAnswers[currentIdx] = null;
    handleNext();
}

function handleNext() {
    if (currentIdx < quizData.questions.length - 1) {
        currentIdx++;
        renderQuestion();
    } else {
        finishQuiz();
    }
}

function finishQuiz() {
    clearInterval(timerInterval);
    activeView.style.display = 'none';
    summaryView.style.display = 'grid';
    
    // Calculate Score
    let correct = 0;
    quizData.questions.forEach((q, i) => {
        if (userAnswers[i] === q.answer) correct++;
    });
    
    const total = quizData.questions.length;
    const mastery = Math.round((correct / total) * 100);
    const xp = correct * 50;
    
    // Animate Gauge
    const fill = document.getElementById('mastery-fill');
    const circumference = 2 * Math.PI * 90; // 565.48
    const offset = circumference - (mastery / 100) * circumference;
    
    setTimeout(() => {
        fill.style.strokeDasharray = `${circumference - offset} ${circumference}`;
        document.getElementById('mastery-val').textContent = `${mastery}%`;
    }, 300);

    // Update Stats
    document.getElementById('xp-earned').textContent = `+${xp}`;
    document.getElementById('correct-count').textContent = `${correct}/${total}`;
    document.getElementById('total-time').textContent = document.getElementById('timer-val').textContent;
    
    // Recommendation text based on score
    if (mastery < 50) {
        document.getElementById('rec-text').textContent = "I've noticed you struggled with some fundamental concepts. Let's go through the summary notes together before the next quiz.";
    } else if (mastery < 90) {
        document.getElementById('rec-text').textContent = "Great progress! You're almost there. A quick review of the specific missed concepts will push you to 100% mastery.";
    } else {
        document.getElementById('rec-text').textContent = "Exceptional! You've mastered this material. I recommend exploring related advanced topics or starting a new study set.";
    }

    // Save result to database (mocking API call)
    saveResult(correct, total, mastery);
}

async function saveResult(correct, total, mastery) {
    try {
        await fetch('php/api/progress.php?action=save_quiz', {
            method: 'POST',
            body: JSON.stringify({
                set_id: setId,
                score: mastery,
                correct_count: correct,
                total_questions: total
            })
        });
    } catch (err) {
        console.warn('Could not save progress:', err);
    }
}
