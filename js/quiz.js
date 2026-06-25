/**
 * Kakalika AI Quiz Engine v3
 * – Quiz type picker → API → question rendering → rich review
 */

/* ── Quiz type definitions ─────────────────────────────────── */
const QUIZ_TYPES = [
  { key: 'mixed',        emoji: '🎲', name: 'Mixed',          desc: 'Surprise me! All formats' },
  { key: 'mcq',          emoji: '⚔️', name: 'Objectives',     desc: 'Multiple-choice battles' },
  { key: 'true_false',   emoji: '✅', name: 'Quick Fire',     desc: 'True or False sprint' },
  { key: 'riddle',       emoji: '🧩', name: 'Riddles',        desc: 'Lateral-thinking clues' },
  { key: 'puzzle',       emoji: '🧠', name: 'Puzzles',        desc: 'Unscramble & complete' },
  { key: 'fill_blank',   emoji: '✍️', name: 'Fill the Gap',   desc: 'Complete the sentence' },
  { key: 'matching',     emoji: '🔗', name: 'Match Maker',    desc: 'Connect terms & ideas' },
  { key: 'story_quest',  emoji: '📖', name: 'Story Quest',    desc: 'Narrative-based challenges' },
  { key: 'time_trial',   emoji: '⏱️', name: 'Speed Round',    desc: 'Race against the clock' },
  { key: 'boss_battle',  emoji: '👾', name: 'Boss Battle',    desc: 'Epic cumulative challenge' },
  { key: 'word_game',    emoji: '🔍', name: 'Word Detective', desc: 'Find key terms' },
  { key: 'code_breaker', emoji: '💻', name: 'Code Breaker',   desc: 'Decode hidden messages' },
];

/* ── State ─────────────────────────────────────────────────── */
let selectedType  = 'mixed';
let quizData      = null;
let currentIdx    = 0;
let userAnswers   = [];   // stores chosen option text
let skippedList   = [];
let timerSec      = 0;
let timerInterval = null;
let startTime     = null;
let sessionUserId = 'default'; // filled after page load

// Fetch the real user ID from the PHP session so the AI uses the correct knowledge base
(async () => {
  try {
    const r = await fetch('php/api/user.php?action=stats');
    const d = await r.json();
    if (d.success && d.data && d.data.id) {
      sessionUserId = String(d.data.id);
    }
  } catch (e) { /* default stays */ }
})();

/* ── Build type-picker grid (runs immediately; script is at bottom of body) ── */
function initQuizSetup() {
  const grid = document.getElementById('type-grid');
  if (!grid) return;
  grid.innerHTML = '';
  QUIZ_TYPES.forEach(t => {
    const card = document.createElement('div');
    card.className = 'quiz-type-card' + (t.key === 'mixed' ? ' selected' : '');
    card.id = 'type-' + t.key;
    card.innerHTML = `<div class="quiz-type-emoji">${t.emoji}</div>
                      <div class="quiz-type-name">${t.name}</div>
                      <div class="quiz-type-desc">${t.desc}</div>`;
    card.onclick = () => selectType(t.key);
    grid.appendChild(card);
  });
}
initQuizSetup();

function selectType(key) {
  selectedType = key;
  document.querySelectorAll('.quiz-type-card').forEach(c => c.classList.remove('selected'));
  const el = document.getElementById('type-' + key);
  if (el) el.classList.add('selected');
}

/* ── Timer helpers ──────────────────────────────────────────── */
function formatTime(sec) {
  const m = String(Math.floor(sec / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return `${m}:${s}`;
}
function startTimer() {
  startTime = Date.now();
  timerSec  = 0;
  timerInterval = setInterval(() => {
    timerSec++;
    const el = document.getElementById('timer-val');
    if (el) el.textContent = formatTime(timerSec);
  }, 1000);
}
function stopTimer() { clearInterval(timerInterval); }

/* ── Start quiz ─────────────────────────────────────────────── */
async function handleStartQuiz() {
  const countInput = document.getElementById('q-count');
  const count = Math.max(3, Math.min(30, parseInt(countInput.value) || 5));
  const errEl = document.getElementById('setup-error');
  const btn   = document.getElementById('start-quiz-btn');

  errEl.style.display = 'none';
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Generating with AI…';

  try {
    const payload = {
      topic: 'Uploaded Study Materials',
      count,
      style:  selectedType,
      format: selectedType,
      user_id: sessionUserId
    };

    const resp = await fetch('php/api/ai_proxy.php?action=quiz', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(payload)
    });
    const data = await resp.json();

    if (data.error) throw new Error(data.error);
    if (!data.questions || data.questions.length === 0) throw new Error('No questions received from AI.');

    quizData    = data;
    userAnswers = new Array(data.questions.length).fill(undefined);
    currentIdx  = 0;
    skippedList = [];

    // Switch screens
    document.getElementById('screen-setup').classList.add('hidden');
    document.getElementById('screen-quiz').classList.remove('hidden');

    startTimer();
    renderQuestion();
  } catch (err) {
    errEl.textContent = '⚠️ ' + (err.message || 'Could not load quiz. Is the AI service running?');
    errEl.style.display = 'block';
  } finally {
    btn.disabled = false;
    btn.innerHTML = '⚡ Start Quiz';
  }
}

/* ── Render a question ──────────────────────────────────────── */
function renderQuestion() {
  const q     = quizData.questions[currentIdx];
  const total = quizData.questions.length;

  document.getElementById('q-current').textContent   = currentIdx + 1;
  document.getElementById('q-total').textContent     = total;
  document.getElementById('progress-bar').style.width = `${((currentIdx + 1) / total) * 100}%`;
  document.getElementById('skipped-count').textContent = skippedList.length;

  // type badge
  const badge = document.getElementById('q-type-badge');
  const typeInfo = QUIZ_TYPES.find(t => q.type && q.type.toLowerCase().includes(t.name.toLowerCase())) || QUIZ_TYPES[0];
  badge.textContent = (q.type || '🎮 Quiz');

  // Question text
  document.getElementById('q-text').textContent = q.question;

  // Options
  const box = document.getElementById('options-container');
  box.innerHTML = '';
  const labels = ['A', 'B', 'C', 'D', 'E'];

  if (q.options && q.options.length > 0) {
    q.options.forEach((opt, i) => {
      const btn = document.createElement('div');
      btn.className = 'option-btn';
      btn.innerHTML = `<div class="option-label">${labels[i] || i + 1}</div>
                       <div class="option-content">${esc(opt)}</div>`;
      // Restore prior selection
      if (userAnswers[currentIdx] === opt) btn.classList.add('selected');
      btn.onclick = () => selectOption(btn, opt);
      box.appendChild(btn);
    });
  } else {
    // Open-ended (fill-in-blank, code-breaker, etc.)
    const inp = document.createElement('input');
    inp.type  = 'text';
    inp.id    = 'open-input';
    inp.placeholder = 'Type your answer…';
    inp.style.cssText = 'width:100%;padding:14px 18px;border:2px solid var(--quiz-border);border-radius:12px;font-size:16px;font-family:Outfit,sans-serif;color:var(--quiz-text);background:var(--quiz-card-bg);outline:none;transition:border-color .2s;';
    inp.onfocus = () => inp.style.borderColor = 'var(--quiz-primary)';
    inp.onblur  = () => inp.style.borderColor = 'var(--quiz-border)';
    if (userAnswers[currentIdx]) inp.value = userAnswers[currentIdx];
    inp.oninput = () => {
      userAnswers[currentIdx] = inp.value.trim();
      document.getElementById('next-btn').classList.remove('hidden');
    };
    box.appendChild(inp);
  }

  // Hint
  const hintBox = document.getElementById('ai-hint-box');
  const hintTxt = document.getElementById('hint-text');
  if (q.hint) {
    hintBox.style.display = 'flex';
    hintTxt.style.display = 'none';
    document.getElementById('hint-button').onclick = () => {
      hintTxt.textContent    = q.hint;
      hintTxt.style.display  = 'block';
    };
  } else {
    hintBox.style.display = 'none';
  }

  // Next button
  const nextBtn = document.getElementById('next-btn');
  if (userAnswers[currentIdx] !== undefined) {
    nextBtn.classList.remove('hidden');
  } else {
    nextBtn.classList.add('hidden');
  }
}

/* ── Option selection ───────────────────────────────────────── */
function selectOption(btn, value) {
  document.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected'));
  btn.classList.add('selected');
  userAnswers[currentIdx] = value;
  document.getElementById('next-btn').classList.remove('hidden');
}

/* ── Skip ───────────────────────────────────────────────────── */
function skipQuestion() {
  userAnswers[currentIdx] = null;
  if (!skippedList.includes(currentIdx)) skippedList.push(currentIdx);
  nextQuestion();
}

/* ── Next question ──────────────────────────────────────────── */
function nextQuestion() {
  document.getElementById('hint-text').style.display = 'none';
  if (currentIdx < quizData.questions.length - 1) {
    currentIdx++;
    renderQuestion();
  } else {
    finishQuiz();
  }
}

/* ── Escape helper ──────────────────────────────────────────── */
function esc(s) {
  return String(s)
    .replace(/&/g,'&amp;')
    .replace(/</g,'&lt;')
    .replace(/>/g,'&gt;');
}

/* ── Check answer correctness ───────────────────────────────── */
function isCorrect(q, answer) {
  if (!answer) return false;
  const rawUa = answer.trim().toLowerCase();
  const rawCa = (q.correct_answer || q.answer || '').trim().toLowerCase();
  
  // Strip prefixes like "a) ", "b) " to compare the actual text
  const ua = rawUa.replace(/^[a-z]\)[\s]*/, '');
  const ca = rawCa.replace(/^[a-z]\)[\s]*/, '');
  
  if (ua === ca) return true;
  
  // If one string is inside the other
  if (ua.length > 3 && ca.length > 3) {
    if (ua.includes(ca) || ca.includes(ua)) return true;
  }
  
  // Letter match (A/B/C/D) fallback using raw strings
  if (rawUa.length === 1 && rawCa.length >= 1 && rawUa === rawCa[0]) return true;
  
  // Partial string match ≥ 0.7
  if (ua.length > 8 && ca.length > 8) {
    let matches = 0;
    for (let i = 0; i < Math.min(ua.length, ca.length); i++) {
      if (ua[i] === ca[i]) matches++;
    }
    if (matches / Math.max(ua.length, ca.length) > 0.7) return true;
  }
  return false;
}

/* ── Finish quiz ────────────────────────────────────────────── */
function finishQuiz() {
  stopTimer();
  const elapsed = timerSec;

  // Tally synchronously
  let correctCount = 0, wrongCount = 0, skippedCount = 0;
  quizData.questions.forEach((q, i) => {
    const a = userAnswers[i];
    if (a === null || a === undefined) { skippedCount++; }
    else if (isCorrect(q, a)) { correctCount++; }
    else { wrongCount++; }
  });

  const total = quizData.questions.length;
  const pct   = Math.round((correctCount / total) * 100);

  // Grade
  let grade = '🌱 Keep Practising!';
  if (pct >= 90)      grade = '🌟 A+ LEGENDARY!';
  else if (pct >= 80) grade = '📚 A — Excellent!';
  else if (pct >= 70) grade = '📖 B — Great Job!';
  else if (pct >= 60) grade = '📝 C — Good Effort!';
  else if (pct >= 50) grade = '💪 D — Keep Trying!';

  // Show results screen IMMEDIATELY — no async blocking
  document.getElementById('screen-quiz').classList.add('hidden');
  document.getElementById('screen-results').classList.remove('hidden');

  document.getElementById('res-percent').textContent = pct + '%';
  document.getElementById('res-grade').textContent   = grade;
  document.getElementById('res-correct').textContent = correctCount;
  document.getElementById('res-wrong').textContent   = wrongCount;
  document.getElementById('res-skipped').textContent = skippedCount;
  document.getElementById('res-time').textContent    = formatTime(elapsed);

  // Build per-question review cards
  buildReviewCards();

  // Fetch AI review explanations in background (non-blocking)
  fetchAIReview(correctCount, wrongCount, total);

  // Save quiz progress in background — never navigate away
  (async () => {
    try {
      await api.warmup();
      const saveResp = await api.post('php/api/progress.php?action=save_quiz', {
        score: pct,
        correct_count: correctCount,
        total_questions: total,
        time_taken: elapsed
      });
      if (saveResp && saveResp.success) {
        console.log('Quiz progress saved to database.');
      } else {
        console.warn('Quiz save issue:', saveResp);
      }
    } catch (e) {
      console.error('Quiz save error:', e);
    }
  })();
}


/* ── Build review cards ─────────────────────────────────────── */
function buildReviewCards() {
  const container = document.getElementById('review-list');
  container.innerHTML = '';

  quizData.questions.forEach((q, i) => {
    const ans     = userAnswers[i];
    const isSkip  = ans === null || ans === undefined;
    const correct  = !isSkip && isCorrect(q, ans);
    const status   = isSkip ? 'skipped' : (correct ? 'correct' : 'wrong');

    const card = document.createElement('div');
    card.className = `review-card ${status}`;
    card.id = `review-card-${i}`;

    const badgeLabel = status === 'correct' ? '✓ Correct' : status === 'skipped' ? '— Skipped' : '✗ Wrong';

    const yourAnswerHtml = isSkip
      ? `<span style="color:#f59e0b;">You skipped this question</span>`
      : `<span class="review-your-ans">Your answer: <strong>${esc(ans)}</strong></span>`;

    const correctAnswerHtml = !correct
      ? `<span class="review-right-ans">✓ Correct answer: <strong>${esc(q.correct_answer || q.answer || 'See explanation')}</strong></span>`
      : '';

    card.innerHTML = `
      <div class="review-card-header">
        <div class="review-q-text">Q${i + 1}. ${esc(q.question)}</div>
        <span class="review-badge ${status}">${badgeLabel}</span>
      </div>
      <div class="review-answers">
        ${yourAnswerHtml}
        ${correctAnswerHtml}
      </div>
      ${q.explanation
        ? `<div class="review-explanation"><div class="review-explanation-label">💡 Explanation</div>${esc(q.explanation)}</div>`
        : `<div class="ai-review-loading" id="ai-exp-${i}">${status !== 'correct' ? '⏳ Kakalika AI is reviewing this question…' : ''}</div>`
      }
    `;
    container.appendChild(card);
  });
}

/* ── Fetch AI explanations for wrong answers ─────────────────── */
async function fetchAIReview(correct, wrong, total) {
  if (wrong === 0 && skippedList.length === 0) return; // All correct — no need

  // Build a targeted prompt for missed questions
  const missedItems = quizData.questions
    .map((q, i) => {
      const ans    = userAnswers[i];
      const isSkip = ans === null || ans === undefined;
      const ok     = !isSkip && isCorrect(q, ans);
      if (ok) return null;
      return {
        index: i,
        question: q.question,
        correct_answer: q.correct_answer || q.answer || '',
        user_answer: isSkip ? '(skipped)' : (ans || ''),
        explanation: q.explanation || ''
      };
    })
    .filter(Boolean);

  if (missedItems.length === 0) return;

  // Build prompt for OpenAI via the chat endpoint
  const prompt = `A student just completed a quiz and got ${correct}/${total} correct.\n\n` +
    `For each of the following WRONG or SKIPPED questions, give a short, friendly, encouraging explanation of:\n` +
    `1. Why the correct answer is right\n` +
    `2. A quick tip to remember this next time\n\n` +
    `Format your response as a JSON array: [{\"index\": 0, \"explanation\": \"...\"}, ...]\n\n` +
    `MISSED QUESTIONS:\n${JSON.stringify(missedItems, null, 2)}`;

  try {
    const resp = await fetch('php/api/ai_proxy.php?action=chat', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ question: prompt, history: [], user_id: sessionUserId })
    });
    const data = await resp.json();
    const raw  = data.answer || '';

    // Extract JSON array from response
    const jsonMatch = raw.match(/\[[\s\S]*\]/);
    if (!jsonMatch) return;
    const explanations = JSON.parse(jsonMatch[0]);

    // Inject explanations into cards
    explanations.forEach(item => {
      const el = document.getElementById(`ai-exp-${item.index}`);
      if (el && item.explanation) {
        el.outerHTML = `<div class="review-explanation">
          <div class="review-explanation-label">🤖 Kakalika AI Explanation</div>
          ${esc(item.explanation)}
        </div>`;
      }
    });
  } catch (e) {
    console.warn('AI review failed:', e);
  }
}
