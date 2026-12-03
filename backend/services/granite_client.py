"""
services/granite_client.py — IBM Granite via watsonx.ai REST API.

Uses direct HTTP calls only (no ibm-watsonx-ai SDK) to stay within
Vercel's 500 MB Lambda bundle size limit.
"""

import requests


def _settings():
    from config import settings
    return settings


def _get_iam_token(api_key: str) -> str:
    """Exchange IBM Cloud API key for a short-lived IAM Bearer token."""
    resp = requests.post(
        'https://iam.cloud.ibm.com/identity/token',
        data={
            'grant_type': 'urn:ibm:params:oauth:grant-type:apikey',
            'apikey': api_key,
        },
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()['access_token']


def generate(
    prompt: str,
    max_new_tokens: int = 800,
    temperature: float = 0.7,
    system_prompt: str = '',
) -> str:
    """
    Call IBM Granite on watsonx.ai and return the generated text string.

    Args:
        prompt:          The user/RAG prompt.
        max_new_tokens:  Maximum tokens to generate.
        temperature:     0 = deterministic, 1 = creative.
        system_prompt:   Optional system instruction prepended to the prompt.

    Returns:
        Generated text string from IBM Granite.

    Raises:
        RuntimeError: if credentials are missing or the API call fails.
    """
    cfg = _settings()

    if not cfg.WATSONX_API_KEY or not cfg.WATSONX_PROJECT_ID:
        raise RuntimeError(
            'IBM watsonx.ai credentials are not configured. '
            'Set WATSONX_API_KEY and WATSONX_PROJECT_ID in Vercel Environment Variables.'
        )

    full_prompt = f"{system_prompt}\n\n{prompt}".strip() if system_prompt else prompt

    # Get IAM Bearer token
    token = _get_iam_token(cfg.WATSONX_API_KEY)

    # Call watsonx.ai text generation REST API
    url = f"{cfg.WATSONX_URL}/ml/v1/text/generation?version=2023-05-29"
    payload = {
        'model_id': cfg.GRANITE_MODEL_ID,
        'input': full_prompt,
        'parameters': {
            'max_new_tokens': max_new_tokens,
            'temperature': temperature,
            'repetition_penalty': 1.1,
        },
        'project_id': cfg.WATSONX_PROJECT_ID,
    }
    resp = requests.post(
        url,
        json=payload,
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
        },
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    return data['results'][0]['generated_text'].strip()
