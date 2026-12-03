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

    # Gemini API keys always start with 'AIza' — skip fast if key looks wrong
    if not cfg.GEMINI_API_KEY.startswith('AIza'):
        raise ValueError(f'Gemini API key appears invalid (expected AIza... prefix)')

    url = (
        f'https://generativelanguage.googleapis.com/v1beta/models/'
        f'{cfg.GEMINI_MODEL}:generateContent?key={cfg.GEMINI_API_KEY}'
    )

    contents = []

    # Use systemInstruction for Gemini 1.5+
    payload = {
        'contents': [{'role': 'user', 'parts': [{'text': prompt[:6000]}]}],
        'generationConfig': {
            'maxOutputTokens': max_tokens,
            'temperature': temperature,
        },
    }

    if system_prompt:
        payload['system_instruction'] = {
            'parts': [{'text': system_prompt[:2000]}]
        }

    resp = requests.post(url, json=payload, timeout=30)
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
        # Groq has an 8192-token context limit — truncate system prompt to be safe
        truncated_system = system_prompt[:3000]
        messages.append({'role': 'system', 'content': truncated_system})
    # Truncate user prompt too so total stays under limit
    messages.append({'role': 'user', 'content': prompt[:4000]})

    payload = {
        'model': cfg.GROQ_MODEL,
        'messages': messages,
        'max_tokens': min(max_tokens, 1024),   # Groq free tier cap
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
