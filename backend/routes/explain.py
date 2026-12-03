"""
routes/explain.py — Concept explanation endpoint.

POST /api/explain — plain-language telecom concept explanation via IBM Granite + RAG
"""

from flask import Blueprint, request, jsonify

explain_bp = Blueprint('explain', __name__)


@explain_bp.route('/explain', methods=['POST'])
def explain_concept():
    """
    Accept a telecom concept and detail level, retrieve relevant context,
    and return a plain-language explanation from IBM Granite.

    Request body:
        {
            "concept": "OFDM modulation",
            "detail_level": "beginner"   // beginner | intermediate | advanced
        }

    Response:
        {
            "explanation": "OFDM stands for...",
            "sources": [{"filename": "...", "page": 1, "excerpt": "..."}]
        }
    """
    from services.rag_engine import explain_concept as rag_explain

    data = request.get_json(silent=True) or {}
    concept = (data.get('concept') or '').strip()
    detail_level = data.get('detail_level', 'beginner')

    if not concept:
        return jsonify({'error': 'concept field is required'}), 400

    if detail_level not in ('beginner', 'intermediate', 'advanced'):
        detail_level = 'beginner'

    try:
        result = rag_explain(concept=concept, detail_level=detail_level)
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503
    except Exception as e:
        return jsonify({'error': f'Explanation error: {str(e)}'}), 500

    return jsonify(result)
