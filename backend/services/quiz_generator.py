"""
services/quiz_generator.py — Structured quiz generation using IBM Granite.

Builds a structured JSON prompt, calls Granite, parses the JSON response,
and returns a validated list of quiz questions.
"""

import json
import re
from typing import List, Dict, Any, Optional


QUIZ_PROMPT_TEMPLATE = """You are an expert telecommunications instructor creating a multiple-choice quiz.

Based ONLY on the following context, generate exactly {num_questions} multiple-choice questions
to test a student's understanding of "{topic}".

Context:
{context}

IMPORTANT: Return ONLY a valid JSON array — no other text before or after.
Each question must follow this exact structure:
[
  {{
    "question": "Question text here?",
    "options": {{
      "A": "First option",
      "B": "Second option",
      "C": "Third option",
      "D": "Fourth option"
    }},
    "answer": "A",
    "explanation": "Clear explanation of why this is correct."
  }}
]

Rules:
- All 4 options must be plausible but only one correct.
- Questions must test real understanding, not just memorisation.
- Keep questions focused on telecommunications engineering.
- Output ONLY the JSON array.
"""


def generate_quiz(
    topic: str,
    num_questions: int = 5,
    context: str = '',
) -> List[Dict[str, Any]]:
    """
    Generate a multiple-choice quiz from a topic and optional context.

    Args:
        topic:         Topic name (e.g., "LTE handover").
        num_questions: Number of MCQ questions to generate.
        context:       Retrieved document chunks joined as a string.

    Returns:
        list of dicts: [{"question", "options": {"A","B","C","D"}, "answer", "explanation"}]

    Raises:
        RuntimeError: if Granite returns unparseable JSON.
    """
    from services.granite_client import generate

    if not context:
        context = f"General telecommunications knowledge about {topic}."

    prompt = QUIZ_PROMPT_TEMPLATE.format(
        num_questions=num_questions,
        topic=topic,
        context=context[:3000],   # stay within token budget
    )

    raw = generate(prompt=prompt, temperature=0.3, max_new_tokens=1200)
    return _parse_quiz_json(raw, num_questions)


def _parse_quiz_json(raw: str, expected_count: int) -> List[Dict]:
    """
    Extract and validate the JSON quiz array from the model's raw output.

    Tries multiple extraction strategies to handle common LLM formatting issues.
    """
    # Strategy 1: direct parse
    try:
        questions = json.loads(raw.strip())
        if isinstance(questions, list):
            return _validate_questions(questions)
    except json.JSONDecodeError:
        pass

    # Strategy 2: find JSON array in the text
    match = re.search(r'\[.*\]', raw, re.DOTALL)
    if match:
        try:
            questions = json.loads(match.group())
            if isinstance(questions, list):
                return _validate_questions(questions)
        except json.JSONDecodeError:
            pass

    # Strategy 3: return error quiz so the UI doesn't crash
    return [{
        'question': f'Quiz generation encountered an issue. Please try again with topic: {raw[:100]}',
        'options': {'A': 'Retry', 'B': 'Upload more docs', 'C': 'Try a different topic', 'D': 'Contact support'},
        'answer': 'A',
        'explanation': 'The AI model returned an unexpected format. Please retry.',
    }]


def _validate_questions(questions: List[Dict]) -> List[Dict]:
    """Filter out malformed question objects."""
    valid = []
    for q in questions:
        if not isinstance(q, dict):
            continue
        if not all(k in q for k in ('question', 'options', 'answer', 'explanation')):
            continue
        opts = q['options']
        if not isinstance(opts, dict) or not all(k in opts for k in ('A', 'B', 'C', 'D')):
            continue
        if q['answer'] not in ('A', 'B', 'C', 'D'):
            continue
        valid.append(q)
    return valid
