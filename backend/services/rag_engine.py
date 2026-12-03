"""
services/rag_engine.py — Retrieval-Augmented Generation pipeline.

Retrieves the most relevant document chunks from ChromaDB, assembles a
structured prompt, calls IBM Granite, and returns the answer + sources.
"""

from typing import List, Dict, Any, Optional


SYSTEM_PROMPT = """You are TelecomBot, an expert AI teaching assistant specialising in
telecommunications engineering. Your role is to help students learn telecom concepts clearly.

Instructions:
- Use ONLY the provided context to answer the question.
- Explain concepts in clear, simple language with examples where helpful.
- Use bullet points or numbered lists for multi-step explanations.
- If the answer is not found in the context, say: "I don't have enough information in the
  uploaded documents to answer this. Please upload relevant study materials first."
- Never fabricate technical specifications or standards details.
- Keep answers focused and educational.

Context from uploaded documents:
{context}
"""

CONCEPT_PROMPT = """You are TelecomBot, an expert telecom instructor explaining concepts to students.

Explain the following telecommunications concept at the {detail_level} level:
"{concept}"

Use the following context from the student's uploaded materials (if available):
{context}

Your explanation should:
- Start with a one-sentence summary
- Explain how it works step by step
- Give a real-world example
- Mention why it matters in modern networks
- Use simple, student-friendly language for 'beginner', technical depth for 'advanced'
"""


def answer_query(
    query: str,
    history: Optional[List[Dict]] = None,
    top_k: int = 5,
) -> Dict[str, Any]:
    """
    Full RAG pipeline: retrieve → prompt → generate → return.

    Args:
        query:   The student's question.
        history: Prior conversation turns [{"role": "user"|"assistant", "content": "..."}]
        top_k:   Number of context chunks to retrieve.

    Returns:
        {
            "answer":  "...",
            "sources": [{"filename": "...", "page": N, "excerpt": "..."}]
        }
    """
    from services.vector_store import query_similar
    from services.granite_client import generate

    # 1. Retrieve relevant chunks
    chunks = query_similar(query, top_k=top_k)

    # 2. Build context string
    context = _build_context(chunks)

    # 3. Build history string
    history_str = _build_history(history or [])

    # 4. Assemble user prompt
    if history_str:
        user_prompt = f"Conversation so far:\n{history_str}\n\nNew question: {query}"
    else:
        user_prompt = f"Question: {query}"

    system = SYSTEM_PROMPT.format(context=context if context else "No documents uploaded yet.")

    # 5. Call IBM Granite
    answer = generate(prompt=user_prompt, system_prompt=system, temperature=0.6)

    # 6. Format sources
    sources = [
        {
            'filename': c['filename'],
            'page': c['page'],
            'excerpt': c['text'][:200] + ('…' if len(c['text']) > 200 else ''),
        }
        for c in chunks
    ]

    return {'answer': answer, 'sources': sources}


def explain_concept(
    concept: str,
    detail_level: str = 'beginner',
    top_k: int = 4,
) -> Dict[str, Any]:
    """
    RAG-augmented concept explanation.

    Args:
        concept:      Telecom concept name, e.g. "OFDM".
        detail_level: 'beginner', 'intermediate', or 'advanced'.
        top_k:        Number of context chunks to retrieve.

    Returns:
        {"explanation": "...", "sources": [...]}
    """
    from services.vector_store import query_similar
    from services.granite_client import generate

    chunks = query_similar(concept, top_k=top_k)
    context = _build_context(chunks) or "No uploaded documents found. Using general knowledge."

    prompt = CONCEPT_PROMPT.format(
        concept=concept,
        detail_level=detail_level,
        context=context,
    )

    explanation = generate(prompt=prompt, temperature=0.5, max_new_tokens=900)

    sources = [
        {
            'filename': c['filename'],
            'page': c['page'],
            'excerpt': c['text'][:200] + ('…' if len(c['text']) > 200 else ''),
        }
        for c in chunks
    ]

    return {'explanation': explanation, 'sources': sources}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_context(chunks: List[Dict]) -> str:
    if not chunks:
        return ''
    parts = []
    for i, c in enumerate(chunks, 1):
        source = f"[{c['filename']}, page {c['page']}]"
        parts.append(f"--- Source {i} {source} ---\n{c['text']}")
    return '\n\n'.join(parts)


def _build_history(history: List[Dict]) -> str:
    if not history:
        return ''
    lines = []
    for turn in history[-6:]:   # keep last 6 turns to stay within token budget
        role = 'Student' if turn.get('role') == 'user' else 'TelecomBot'
        lines.append(f"{role}: {turn.get('content', '')}")
    return '\n'.join(lines)
