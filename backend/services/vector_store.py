"""
services/vector_store.py — Lightweight in-memory vector store using TF-IDF.

Replaces ChromaDB + sentence-transformers to stay within Vercel's 500 MB
Lambda size limit. Uses pure-Python TF-IDF with numpy cosine similarity —
no ML frameworks, no ONNX, no PyTorch required.

Storage:
  - Local dev:  persists to a JSON file at CHROMA_DB_PATH/store.json
  - Vercel:     persists to /tmp/vectorstore/store.json (per cold-start)

For production with true persistence, replace _load/_save with a call to
an external store (Supabase, Upstash Redis, etc.).
"""

import os
import json
import math
import hashlib
import re
from typing import List, Dict, Any
from collections import Counter

from services.document_processor import DocumentChunk

# ---------------------------------------------------------------------------
# In-process store: list of { id, text, filename, page, chunk_index, tf }
# ---------------------------------------------------------------------------
_store: List[Dict] = []
_store_loaded = False


def _store_path() -> str:
    from config import settings
    os.makedirs(settings.CHROMA_DB_PATH, exist_ok=True)
    return os.path.join(settings.CHROMA_DB_PATH, 'store.json')


def _load_store():
    global _store, _store_loaded
    if _store_loaded:
        return
    path = _store_path()
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                _store = json.load(f)
        except Exception:
            _store = []
    _store_loaded = True


def _save_store():
    path = _store_path()
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(_store, f, ensure_ascii=False)


# ---------------------------------------------------------------------------
# TF-IDF helpers
# ---------------------------------------------------------------------------

def _tokenize(text: str) -> List[str]:
    """Lowercase, strip punctuation, return word tokens."""
    return re.findall(r'[a-z0-9]+', text.lower())


def _tf(tokens: List[str]) -> Dict[str, float]:
    """Term frequency: count / total."""
    counts = Counter(tokens)
    total = max(len(tokens), 1)
    return {w: c / total for w, c in counts.items()}


def _cosine(tf_a: Dict[str, float], tf_b: Dict[str, float]) -> float:
    """Cosine similarity between two TF dicts."""
    shared = set(tf_a) & set(tf_b)
    if not shared:
        return 0.0
    dot = sum(tf_a[w] * tf_b[w] for w in shared)
    mag_a = math.sqrt(sum(v * v for v in tf_a.values()))
    mag_b = math.sqrt(sum(v * v for v in tf_b.values()))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def add_documents(chunks: List[DocumentChunk]) -> int:
    """
    Index a list of DocumentChunk objects into the in-memory + persisted store.

    Returns:
        Number of new chunks stored (duplicates skipped).
    """
    _load_store()
    existing_ids = {doc['id'] for doc in _store}
    added = 0

    for chunk in chunks:
        cid = _chunk_id(chunk)
        if cid in existing_ids:
            continue
        tokens = _tokenize(chunk.text)
        _store.append({
            'id':          cid,
            'text':        chunk.text,
            'filename':    chunk.filename,
            'page':        chunk.page,
            'chunk_index': chunk.chunk_index,
            'tf':          _tf(tokens),
        })
        existing_ids.add(cid)
        added += 1

    if added:
        _save_store()
    return added


def query_similar(query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Return the top-K most similar document chunks for a query string.

    Returns:
        list of dicts: [{ 'text', 'filename', 'page', 'score' }]
    """
    _load_store()
    if not _store:
        return []

    query_tf = _tf(_tokenize(query_text))
    scored = []
    for doc in _store:
        score = _cosine(query_tf, doc['tf'])
        if score > 0:
            scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {
            'text':     d['text'],
            'filename': d['filename'],
            'page':     d['page'],
            'score':    round(s, 4),
        }
        for s, d in scored[:top_k]
    ]


def get_document_list() -> List[Dict[str, Any]]:
    """Return a list of unique documents with chunk counts."""
    _load_store()
    seen: Dict[str, Dict] = {}
    for doc in _store:
        fn = doc['filename']
        if fn not in seen:
            seen[fn] = {'filename': fn, 'chunks': 0}
        seen[fn]['chunks'] += 1
    return list(seen.values())


def delete_document(filename: str) -> int:
    """Delete all chunks belonging to filename. Returns count deleted."""
    global _store
    _load_store()
    before = len(_store)
    _store = [d for d in _store if d['filename'] != filename]
    deleted = before - len(_store)
    if deleted:
        _save_store()
    return deleted


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _chunk_id(chunk: DocumentChunk) -> str:
    key = f"{chunk.filename}_{chunk.page}_{chunk.chunk_index}"
    return hashlib.md5(key.encode()).hexdigest()
