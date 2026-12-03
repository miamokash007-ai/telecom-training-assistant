"""
services/ai_client.py — AI generation client.

Primary:  Google Gemini  (gemini-1.5-flash)
Fallback: Groq / LLaMA3  (llama3-8b-8192)

Both are called via their REST APIs — no heavy SDKs required,
keeping the Vercel bundle size well under 500 MB.
"""

import requests


def _settings():
    from config import settings
    return settings


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate(
    prompt: str,
    system_prompt: str = '',
    max_tokens: int = 800,
    temperature: float = 0.7,
) -> str:
    """
    Generate text using Gemini (primary) with Groq as automatic fallback.

    Args:
        prompt:        User / RAG prompt text.
        system_prompt: System instruction (role + rules).
        max_tokens:    Maximum output tokens.
        temperature:   0 = focused/deterministic, 1 = creative.

    Returns:
        Generated text string.

    Raises:
        RuntimeError: if both providers fail or no keys are configured.
    """
    cfg = _settings()

    if not cfg.GEMINI_API_KEY and not cfg.GROQ_API_KEY:
        raise RuntimeError(
            'No AI API keys configured. '
            'Set GEMINI_API_KEY and/or GROQ_API_KEY in your .env file.'
        )

    # Try Gemini first
    if cfg.GEMINI_API_KEY:
        try:
            return _gemini(cfg, prompt, system_prompt, max_tokens, temperature)
        except Exception as e:
            if not cfg.GROQ_API_KEY:
                raise RuntimeError(f'Gemini error: {e}') from e
            # fall through to Groq
            print(f'[ai_client] Gemini failed ({e}), trying Groq fallback...')

    # Groq fallback
    if cfg.GROQ_API_KEY:
        try:
            return _groq(cfg, prompt, system_prompt, max_tokens, temperature)
        except Exception as e:
            raise RuntimeError(f'Groq fallback also failed: {e}') from e

    raise RuntimeError('No AI provider available.')


# ---------------------------------------------------------------------------
# Gemini REST implementation
# ---------------------------------------------------------------------------

def _gemini(cfg, prompt: str, system_prompt: str, max_tokens: int, temperature: float) -> str:
    """Call Gemini 1.5 Flash via REST API."""
    url = (
        f'https://generativelanguage.googleapis.com/v1beta/models/'
        f'{cfg.GEMINI_MODEL}:generateContent?key={cfg.GEMINI_API_KEY}'
    )

    contents = []

    # Gemini uses a 'contents' array; prepend system prompt as a user turn if present
    if system_prompt:
        contents.append({
            'role': 'user',
            'parts': [{'text': system_prompt}],
        })
        contents.append({
            'role': 'model',
            'parts': [{'text': 'Understood. I will follow these instructions.'}],
        })

    contents.append({
        'role': 'user',
        'parts': [{'text': prompt}],
    })

    payload = {
        'contents': contents,
        'generationConfig': {
            'maxOutputTokens': max_tokens,
            'temperature': temperature,
        },
    }

    resp = requests.post(url, json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    return data['candidates'][0]['content']['parts'][0]['text'].strip()


# ---------------------------------------------------------------------------
# Groq REST implementation
# ---------------------------------------------------------------------------

def _groq(cfg, prompt: str, system_prompt: str, max_tokens: int, temperature: float) -> str:
    """Call Groq (LLaMA 3) via OpenAI-compatible REST API."""
    messages = []
    if system_prompt:
        messages.append({'role': 'system', 'content': system_prompt})
    messages.append({'role': 'user', 'content': prompt})

    payload = {
        'model': cfg.GROQ_MODEL,
        'messages': messages,
        'max_tokens': max_tokens,
        'temperature': temperature,
    }

    resp = requests.post(
        'https://api.groq.com/openai/v1/chat/completions',
        json=payload,
        headers={
            'Authorization': f'Bearer {cfg.GROQ_API_KEY}',
            'Content-Type': 'application/json',
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    return data['choices'][0]['message']['content'].strip()
