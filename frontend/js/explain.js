/**
 * explain.js — Concept explainer wired to real /api/explain endpoint.
 */

const explainForm       = document.getElementById('explainForm');
const conceptInput      = document.getElementById('conceptInput');
const explainBtn        = document.getElementById('explainBtn');
const explainLoading    = document.getElementById('explainLoading');
const explanationResult = document.getElementById('explanationResult');
const explanationTopic  = document.getElementById('explanationTopic');
const explanationText   = document.getElementById('explanationText');
const sourcesBox        = document.getElementById('sourcesBox');
const sourcesList       = document.getElementById('sourcesList');

explainForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const concept = conceptInput.value.trim();
  if (!concept) return;

  const detailLevel = document.querySelector('input[name="detailLevel"]:checked').value;

  explanationResult.classList.add('hidden');
  explainLoading.classList.remove('hidden');
  explainBtn.disabled = true;
  explainBtn.textContent = 'Explaining…';

  try {
    const data = await API.post('/api/explain', {
      concept,
      detail_level: detailLevel,
    });
    renderExplanation(concept, data.explanation, data.sources || []);
  } catch (err) {
    const msg = err.message.includes('credentials')
      ? 'IBM Granite credentials are not configured. Please add your watsonx.ai API key to the environment variables.'
      : `Error: ${err.message}`;
    renderExplanation(concept, `⚠️ ${msg}`, []);
  } finally {
    explainLoading.classList.add('hidden');
    explainBtn.disabled = false;
    explainBtn.textContent = 'Explain';
  }
});

function renderExplanation(concept, text, sources) {
  explanationTopic.textContent = concept;
  explanationText.textContent = text;

  if (sources.length) {
    sourcesList.innerHTML = sources.map(s =>
      `<li class="source-item">${s.filename}${s.page ? ` — page ${s.page}` : ''}</li>`
    ).join('');
    sourcesBox.classList.remove('hidden');
  } else {
    sourcesBox.classList.add('hidden');
  }

  explanationResult.classList.remove('hidden');
  explanationResult.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
