/**
 * quiz.js — Quiz generation wired to real /api/quiz endpoint.
 */

const quizForm      = document.getElementById('quizForm');
const topicInput    = document.getElementById('topicInput');
const numQuestions  = document.getElementById('numQuestions');
const quizBtn       = document.getElementById('quizBtn');
const quizLoading   = document.getElementById('quizLoading');
const quizArea      = document.getElementById('quizArea');
const questionsList = document.getElementById('questionsList');
const submitQuizBtn = document.getElementById('submitQuizBtn');
const retryQuizBtn  = document.getElementById('retryQuizBtn');
const quizResult    = document.getElementById('quizResult');
const scoreText     = document.getElementById('scoreText');
const answersReview = document.getElementById('answersReview');

let currentQuiz = [];
let currentTopic = '';

// ---- Generate quiz --------------------------------------------------
quizForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const topic = topicInput.value.trim();
  if (!topic) return;

  currentTopic = topic;
  quizArea.classList.add('hidden');
  quizResult.classList.add('hidden');
  quizLoading.classList.remove('hidden');
  quizBtn.disabled = true;
  quizBtn.textContent = 'Generating…';

  try {
    const data = await API.post('/api/quiz', {
      topic,
      num_questions: parseInt(numQuestions.value),
    });
    currentQuiz = data.questions;
    if (!currentQuiz || !currentQuiz.length) {
      throw new Error('No questions were generated. Try a different topic.');
    }
    renderQuiz(currentQuiz);
  } catch (err) {
    const msg = err.message.includes('credentials')
      ? '⚠️ IBM Granite is not configured. Please add watsonx.ai credentials.'
      : `⚠️ ${err.message}`;
    quizLoading.classList.add('hidden');
    alert(msg);
    quizBtn.disabled = false;
    quizBtn.textContent = 'Generate Quiz';
    return;
  }

  quizLoading.classList.add('hidden');
  quizBtn.disabled = false;
  quizBtn.textContent = 'Generate Quiz';
});

// ---- Render quiz cards ----------------------------------------------
function renderQuiz(questions) {
  questionsList.innerHTML = '';
  questions.forEach((q, i) => {
    const card = document.createElement('div');
    card.className = 'question-card';

    const optionsHtml = Object.entries(q.options).map(([key, val]) => `
      <li>
        <label class="option-label">
          <input type="radio" name="q${i}" value="${key}" />
          <span><strong>${key}.</strong> ${val}</span>
        </label>
      </li>`).join('');

    card.innerHTML = `
      <p class="question-num">Question ${i + 1} of ${questions.length}</p>
      <p class="question-text">${q.question}</p>
      <ul class="options-list">${optionsHtml}</ul>`;
    questionsList.appendChild(card);
  });

  quizArea.classList.remove('hidden');
  submitQuizBtn.classList.remove('hidden');
  retryQuizBtn.classList.add('hidden');
  quizArea.scrollIntoView({ behavior: 'smooth' });
}

// ---- Submit and score -----------------------------------------------
submitQuizBtn.addEventListener('click', () => {
  let correct = 0;
  answersReview.innerHTML = '';

  currentQuiz.forEach((q, i) => {
    const sel = document.querySelector(`input[name="q${i}"]:checked`);
    const userAns = sel ? sel.value : null;
    const ok = userAns === q.answer;
    if (ok) correct++;

    document.querySelectorAll(`input[name="q${i}"]`).forEach(r => {
      const lbl = r.closest('.option-label');
      if (r.value === q.answer) lbl.classList.add('correct');
      else if (r.value === userAns && !ok) lbl.classList.add('wrong');
      r.disabled = true;
    });

    const rev = document.createElement('div');
    rev.className = 'answer-review';
    rev.innerHTML = `
      <p class="answer-review-q">Q${i + 1}: ${q.question}</p>
      <p class="${ok ? 'answer-review-correct' : 'answer-review-wrong'}">
        ${ok ? '✅ Correct' : `❌ Your answer: ${userAns || 'Not answered'} — Correct: ${q.answer}`}
      </p>
      <p class="answer-explanation">💡 ${q.explanation}</p>`;
    answersReview.appendChild(rev);
  });

  const pct = Math.round(correct / currentQuiz.length * 100);
  scoreText.textContent = `${correct} / ${currentQuiz.length} correct (${pct}%)`;
  quizResult.classList.remove('hidden');
  submitQuizBtn.classList.add('hidden');
  retryQuizBtn.classList.remove('hidden');
  quizResult.scrollIntoView({ behavior: 'smooth' });
});

retryQuizBtn.addEventListener('click', () => {
  quizArea.classList.add('hidden');
  quizResult.classList.add('hidden');
  topicInput.value = '';
  topicInput.focus();
});
