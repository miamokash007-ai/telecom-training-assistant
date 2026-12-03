/**
 * chat.js — Chatbot page wired to real /api/chat endpoint.
 */

const chatMessages = document.getElementById('chatMessages');
const chatInput    = document.getElementById('chatInput');
const sendBtn      = document.getElementById('sendBtn');
const clearChatBtn = document.getElementById('clearChatBtn');

let history = [];
const MAX_HISTORY = 10;

// ---- Send message ---------------------------------------------------
async function sendMessage() {
  const text = chatInput.value.trim();
  if (!text) return;

  appendBubble('user', text);
  history.push({ role: 'user', content: text });
  chatInput.value = '';
  autoResize();
  sendBtn.disabled = true;

  const typingId = showTyping();

  try {
    const data = await API.post('/api/chat', {
      message: text,
      history: history.slice(-MAX_HISTORY),
    });

    removeTyping(typingId);
    appendBubble('assistant', data.answer, data.sources || []);
    history.push({ role: 'assistant', content: data.answer });
  } catch (err) {
    removeTyping(typingId);
    const msg = err.message.includes('credentials')
      ? '⚠️ IBM Granite is not configured yet. Please add your watsonx.ai credentials to the environment variables.'
      : `⚠️ Error: ${err.message}`;
    appendBubble('assistant', msg);
  } finally {
    sendBtn.disabled = false;
    chatInput.focus();
  }
}

// ---- DOM helpers ----------------------------------------------------
function appendBubble(role, content, sources = []) {
  const wrap = document.createElement('div');
  wrap.className = `chat-bubble ${role === 'user' ? 'user-bubble' : 'assistant-bubble'}`;

  const bubble = document.createElement('div');
  bubble.className = 'bubble-content';
  bubble.textContent = content;

  if (sources.length) {
    const srcDiv = document.createElement('div');
    srcDiv.className = 'bubble-sources';
    srcDiv.innerHTML = `<span>Sources:</span> ${sources.map(s =>
      `${s.filename}${s.page ? ` p.${s.page}` : ''}`).join(' · ')}`;
    bubble.appendChild(srcDiv);
  }

  const meta = document.createElement('span');
  meta.className = 'bubble-meta';
  meta.textContent = role === 'user' ? 'You' : 'TelecomBot';

  wrap.appendChild(bubble);
  wrap.appendChild(meta);
  chatMessages.appendChild(wrap);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTyping() {
  const id = `typing-${Date.now()}`;
  const wrap = document.createElement('div');
  wrap.id = id;
  wrap.className = 'chat-bubble assistant-bubble typing-indicator';
  wrap.innerHTML = `
    <div class="bubble-content">
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
    </div>
    <span class="bubble-meta">TelecomBot</span>`;
  chatMessages.appendChild(wrap);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return id;
}

function removeTyping(id) {
  document.getElementById(id)?.remove();
}

function autoResize() {
  chatInput.style.height = 'auto';
  chatInput.style.height = Math.min(chatInput.scrollHeight, 160) + 'px';
}

// ---- Events ---------------------------------------------------------
sendBtn.addEventListener('click', sendMessage);

chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && e.ctrlKey) { e.preventDefault(); sendMessage(); }
});
chatInput.addEventListener('input', autoResize);

clearChatBtn.addEventListener('click', () => {
  chatMessages.innerHTML = '';
  history = [];
  appendBubble('assistant',
    'Chat cleared. Ask me anything about telecommunications!');
});
