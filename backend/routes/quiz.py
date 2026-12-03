"""
routes/quiz.py — Quiz generation endpoint.

POST /api/quiz — generate MCQ quiz via IBM Granite + RAG context
"""

from flask import Blueprint, request, jsonify

quiz_bp = Blueprint('quiz', __name__)


@quiz_bp.route('/quiz', methods=['POST'])
def generate_quiz():
    """
    Accept a topic name and optional num_questions, retrieve relevant
    context from the vector store, and return a structured JSON quiz.

    Request body:
        {
            "topic": "5G NR architecture",
            "num_questions": 5
        }

    Response:
        {
            "topic": "5G NR architecture",
            "questions": [
                {
                    "question": "...",
                    "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
                    "answer": "A",
                    "explanation": "..."
                }
            ]
        }
    """
    from services.vector_store import query_similar
    from services.quiz_generator import generate_quiz as quiz_gen

    data = request.get_json(silent=True) or {}
    topic = (data.get('topic') or '').strip()
    num_q = int(data.get('num_questions', 5))

    if not topic:
        return jsonify({'error': 'topic field is required'}), 400

    num_q = max(1, min(num_q, 15))   # clamp 1–15

    try:
        # Retrieve relevant context from vector store
        chunks = query_similar(topic, top_k=6)
        context = '\n\n'.join(c['text'] for c in chunks)

        questions = quiz_gen(topic=topic, num_questions=num_q, context=context)
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        return jsonify({'error': f'Quiz generation error: {str(e)}'}), 500

    return jsonify({'topic': topic, 'questions': questions})
