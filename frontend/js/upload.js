/**
 * upload.js — Document upload page — wired to real /api/upload endpoint.
 */

const dropZone     = document.getElementById('dropZone');
const fileInput    = document.getElementById('fileInput');
const uploadForm   = document.getElementById('uploadForm');
const fileInfo     = document.getElementById('fileInfo');
const uploadBtn    = document.getElementById('uploadBtn');
const uploadStatus = document.getElementById('uploadStatus');
const docList      = document.getElementById('docList');
const noDocsMsg    = document.getElementById('noDocsMsg');

// ---- Initialise: load existing documents ----------------------------
window.addEventListener('DOMContentLoaded', loadDocuments);

async function loadDocuments() {
  try {
    const data = await API.get('/api/documents');
    renderDocList(data.documents || []);
  } catch (_) {
    // Silently ignore on first load — no docs yet
  }
}

// ---- Drop zone ------------------------------------------------------
dropZone.addEventListener('click', () => fileInput.click());

dropZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  dropZone.classList.add('drag-over');
});
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', (e) => {
  e.preventDefault();
  dropZone.classList.remove('drag-over');
  if (e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]);
});
fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) setFile(fileInput.files[0]);
});

function setFile(file) {
  const allowed = ['application/pdf', 'text/plain',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
  if (!allowed.includes(file.type) && !file.name.match(/\.(pdf|txt|docx)$/i)) {
    showStatus('error', '⚠️ Unsupported type. Upload a PDF, TXT, or DOCX file.');
    return;
  }
  const mb = (file.size / 1048576).toFixed(2);
  if (parseFloat(mb) > 50) {
    showStatus('error', '⚠️ File exceeds 50 MB limit.');
    return;
  }
  fileInfo.textContent = `📄 ${file.name}  (${mb} MB)`;
  fileInfo.classList.remove('hidden');
  uploadBtn.disabled = false;
  uploadStatus.classList.add('hidden');
}

// ---- Upload ---------------------------------------------------------
uploadForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const file = fileInput.files[0];
  if (!file) return;

  uploadBtn.disabled = true;
  uploadBtn.textContent = 'Uploading…';

  try {
    const fd = new FormData();
    fd.append('file', file);
    const data = await API.upload('/api/upload', fd);
    showStatus('success', `✅ ${data.filename} — ${data.chunks_stored} chunks stored and indexed.`);
    // Refresh document list
    const docs = await API.get('/api/documents');
    renderDocList(docs.documents || []);
  } catch (err) {
    showStatus('error', `❌ Upload failed: ${err.message}`);
  } finally {
    uploadBtn.disabled = false;
    uploadBtn.textContent = 'Upload & Process';
    fileInput.value = '';
    fileInfo.classList.add('hidden');
    uploadBtn.disabled = true;
  }
});

// ---- Helpers --------------------------------------------------------
function showStatus(type, msg) {
  uploadStatus.className = `status-box ${type}`;
  uploadStatus.textContent = msg;
  uploadStatus.classList.remove('hidden');
}

function renderDocList(docs) {
  docList.innerHTML = '';
  if (!docs.length) {
    noDocsMsg.classList.remove('hidden');
    return;
  }
  noDocsMsg.classList.add('hidden');
  docs.forEach(doc => {
    const li = document.createElement('li');
    li.className = 'doc-item';
    li.innerHTML = `
      <span class="doc-item-name">📄 ${doc.filename}</span>
      <span class="doc-item-meta">${doc.chunks} chunks
        <button class="btn btn-secondary btn-sm delete-btn" data-name="${doc.filename}">Remove</button>
      </span>
    `;
    docList.appendChild(li);
  });

  docList.querySelectorAll('.delete-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      if (!confirm(`Remove "${btn.dataset.name}" from the knowledge base?`)) return;
      try {
        await API.delete(`/api/documents/${encodeURIComponent(btn.dataset.name)}`);
        const docs2 = await API.get('/api/documents');
        renderDocList(docs2.documents || []);
      } catch (err) {
        alert(`Remove failed: ${err.message}`);
      }
    });
  });
}
