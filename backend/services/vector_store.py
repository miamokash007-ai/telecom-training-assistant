"""
services/vector_store.py — ChromaDB vector store management.

Uses ChromaDB with sentence-transformers embeddings for local/persistent storage.
On Vercel (read-only filesystem), falls back to an in-memory store per request.
"""

import os
import json
import hashlib
from typing import List, Dict, Any

from services.document_processor import DocumentChunk

# ---------------------------------------------------------------------------
# ChromaDB — lazy init so the module can be imported without crashing on
# systems where chromadb isn't installed yet.
# ---------------------------------------------------------------------------
_collection = None
_in_memory_docs: List[Dict] = []   # fallback when ChromaDB unavailable


def _get_collection():
    """Return (or lazily initialise) the ChromaDB persistent collection."""
    global _collection
    if _collection is not None:
        return _collection

    try:
        import chromadb
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    except ImportError:
        return None   # will use in-memory fallback

    from config import settings

    # On Vercel /tmp is writable; local uses configured path
    db_path = settings.CHROMA_DB_PATH
    os.makedirs(db_path, exist_ok=True)

    ef = SentenceTransformerEmbeddingFunction(model_name='all-MiniLM-L6-v2')
    client = chromadb.PersistentClient(path=db_path)
    _collection = client.get_or_create_collection(
        name='telecom_docs',
        embedding_function=ef,
        metadata={'hnsw:space': 'cosine'},
    )
    return _collection


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def add_documents(chunks: List[DocumentChunk]) -> int:
    """
    Embed and store a list of DocumentChunk objects.

    Returns:
        Number of chunks stored.
    """
    collection = _get_collection()

    if collection is None:
        # In-memory fallback
        for chunk in chunks:
            _in_memory_docs.append({
                'id': _chunk_id(chunk),
                'text': chunk.text,
                'filename': chunk.filename,
                'page': chunk.page,
                'chunk_index': chunk.chunk_index,
            })
        return len(chunks)

    ids       = [_chunk_id(c) for c in chunks]
    documents = [c.text for c in chunks]
    metadatas = [
        {'filename': c.filename, 'page': c.page, 'chunk_index': c.chunk_index}
        for c in chunks
    ]

    # Upsert in batches of 100 to stay within ChromaDB limits
    batch_size = 100
    for i in range(0, len(chunks), batch_size):
        collection.upsert(
            ids=ids[i:i+batch_size],
            documents=documents[i:i+batch_size],
            metadatas=metadatas[i:i+batch_size],
        )

    return len(chunks)


def query_similar(query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Return the top-K most similar document chunks for a query string.

    Returns:
        list of dicts: [{ 'text': '...', 'filename': '...', 'page': N, 'score': float }]
    """
    collection = _get_collection()

    if collection is None or collection.count() == 0:
        # In-memory keyword fallback
        return _keyword_search(query_text, top_k)

    results = collection.query(
        query_texts=[query_text],
        n_results=min(top_k, collection.count()),
        include=['documents', 'metadatas', 'distances'],
    )

    output = []
    for doc, meta, dist in zip(
        results['documents'][0],
        results['metadatas'][0],
        results['distances'][0],
    ):
        output.append({
            'text': doc,
            'filename': meta.get('filename', 'unknown'),
            'page': meta.get('page', 0),
            'score': round(1 - dist, 4),   # cosine distance → similarity
        })
    return output


def get_document_list() -> List[Dict[str, Any]]:
    """Return a list of unique documents stored in the vector store."""
    collection = _get_collection()

    if collection is None or collection.count() == 0:
        seen = {}
        for doc in _in_memory_docs:
            fn = doc['filename']
            if fn not in seen:
                seen[fn] = {'filename': fn, 'chunks': 0}
            seen[fn]['chunks'] += 1
        return list(seen.values())

    results = collection.get(include=['metadatas'])
    seen = {}
    for meta in results['metadatas']:
        fn = meta.get('filename', 'unknown')
        if fn not in seen:
            seen[fn] = {'filename': fn, 'chunks': 0}
        seen[fn]['chunks'] += 1
    return list(seen.values())


def delete_document(filename: str) -> int:
    """Delete all chunks for a given filename. Returns count deleted."""
    collection = _get_collection()

    if collection is None:
        before = len(_in_memory_docs)
        _in_memory_docs[:] = [d for d in _in_memory_docs if d['filename'] != filename]
        return before - len(_in_memory_docs)

    results = collection.get(where={'filename': filename}, include=['metadatas'])
    ids_to_delete = results['ids']
    if ids_to_delete:
        collection.delete(ids=ids_to_delete)
    return len(ids_to_delete)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _chunk_id(chunk: DocumentChunk) -> str:
    key = f"{chunk.filename}_{chunk.page}_{chunk.chunk_index}"
    return hashlib.md5(key.encode()).hexdigest()


def _keyword_search(query: str, top_k: int) -> List[Dict]:
    """Very simple keyword overlap search for the in-memory fallback."""
    query_words = set(query.lower().split())
    scored = []
    for doc in _in_memory_docs:
        words = set(doc['text'].lower().split())
        overlap = len(query_words & words)
        if overlap > 0:
            scored.append((overlap, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [
        {'text': d['text'], 'filename': d['filename'], 'page': d['page'], 'score': s / 10}
        for s, d in scored[:top_k]
    ]
