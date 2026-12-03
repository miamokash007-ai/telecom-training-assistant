"""
routes/chat.py — Interactive chatbot endpoint.

POST /api/chat  — RAG-augmented conversational chat with IBM Granite
"""

from flask import Blueprint, request, jsonify

chat_bp = Blueprint('chat', __name__)


@chat_bp.route('/chat', methods=['POST'])
def chat():
    """
    Accept a user message and conversation history, retrieve relevant
    document chunks via RAG, and return an IBM Granite-generated answer.

    Request body:
        {
            "message": "What is OFDM?",
            "history": [
                {"role": "user",      "content": "Tell me about LTE"},
                {"role": "assistant", "content": "LTE stands for..."}
            ]
        }

    Response:
        {
            "answer": "OFDM stands for...",
            "sources": [{"filename": "...", "page": 1, "excerpt": "..."}]
        }
    """
    from services.rag_engine import answer_query
    from config import settings

    data = request.get_json(silent=True) or {}
    message = (data.get('message') or '').strip()
    history = data.get('history', [])

    if not message:
        return jsonify({'error': 'message field is required'}), 400

    if len(message) > 4000:
        return jsonify({'error': 'Message too long (max 4000 characters)'}), 400

    # Sanitise history entries
    clean_history = [
        {'role': h.get('role', 'user'), 'content': str(h.get('content', ''))}
        for h in history
        if isinstance(h, dict) and h.get('role') in ('user', 'assistant')
    ][-10:]   # keep last 10 turns max

    try:
        result = answer_query(
            query=message,
            history=clean_history,
            top_k=settings.RAG_TOP_K,
        )
    except RuntimeError as e:
        # Credentials not configured
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        return jsonify({'error': f'AI service error: {str(e)}'}), 500

    return jsonify(result)
