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

    # Groq fallback (with retry on 429)
    if cfg.GROQ_API_KEY:
        return _groq_with_retry(cfg, prompt, system_prompt, max_tokens, temperature)

    raise RuntimeError('No AI provider available.')


# ---------------------------------------------------------------------------
# Gemini REST implementation
# ---------------------------------------------------------------------------

# Models tried in order — lite models have higher availability on free tier
_GEMINI_MODEL_CASCADE = [
    'gemini-flash-lite-latest',
    'gemini-3.5-flash-lite',
    'gemini-3.1-flash-lite',
    'gemini-3.8-flash',
]

def _gemini(cfg, prompt: str, system_prompt: str, max_tokens: int, temperature: float) -> str:
    """Call Gemini via REST API. Cascades through models on 503/429."""
    import time

    # Build the request payload once
    payload = {
        'contents': [{'role': 'user', 'parts': [{'text': prompt[:6000]}]}],
        'generationConfig': {
            'maxOutputTokens': max_tokens,
            'temperature': temperature,
        },
    }
    if system_prompt:
        payload['system_instruction'] = {'parts': [{'text': system_prompt[:2000]}]}

    # Use configured model first, then cascade through fallbacks
    models_to_try = [cfg.GEMINI_MODEL] + [m for m in _GEMINI_MODEL_CASCADE if m != cfg.GEMINI_MODEL]

    last_error = None
    for model in models_to_try:
        url = (
            f'https://generativelanguage.googleapis.com/v1beta/models/'
            f'{model}:generateContent?key={cfg.GEMINI_API_KEY}'
        )
        try:
            resp = requests.post(url, json=payload, timeout=30)
            if resp.status_code in (503, 429):
                last_error = f'{model} returned {resp.status_code}'
                time.sleep(1)
                continue   # try next model
            resp.raise_for_status()
            data = resp.json()
            return data['candidates'][0]['content']['parts'][0]['text'].strip()
        except Exception as e:
            last_error = str(e)
            continue

    raise RuntimeError(f'All Gemini models failed. Last error: {last_error}')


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


def _groq_with_retry(cfg, prompt: str, system_prompt: str, max_tokens: int, temperature: float) -> str:
    """Call Groq with automatic retry on 429 rate-limit responses."""
    import time

    max_attempts = 4
    wait = 5  # seconds between retries

    for attempt in range(1, max_attempts + 1):
        try:
            return _groq(cfg, prompt, system_prompt, max_tokens, temperature)
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 429:
                retry_after = int(e.response.headers.get('retry-after', wait))
                wait_time = max(retry_after, wait) * attempt  # exponential
                print(f'[ai_client] Groq 429 rate limit — waiting {wait_time}s (attempt {attempt}/{max_attempts})')
                time.sleep(wait_time)
            else:
                raise RuntimeError(f'Groq error: {e}') from e
        except Exception as e:
            raise RuntimeError(f'Groq error: {e}') from e

    raise RuntimeError(
        'Groq rate limit exceeded after retries. '
        'The free tier allows 8,000 tokens/minute. '
        'Please wait 1–2 minutes and try again, or add a Gemini API key for a higher-capacity primary AI.'
    )
