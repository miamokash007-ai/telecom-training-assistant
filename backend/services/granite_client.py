"""
services/granite_client.py — IBM Granite / watsonx.ai API wrapper.

Authenticates with IBM Cloud IAM and calls the Granite 3.x instruct model
via the official ibm-watsonx-ai SDK.
"""

import os
import sys

# ---------------------------------------------------------------------------
# Try to import the IBM watsonx.ai SDK. If it's not installed (e.g. during
# Vercel build), we fall back to a direct HTTP call so the import never fails.
# ---------------------------------------------------------------------------
try:
    from ibm_watsonx_ai import APIClient, Credentials
    from ibm_watsonx_ai.foundation_models import ModelInference
    from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams
    _SDK_AVAILABLE = True
except ImportError:
    _SDK_AVAILABLE = False

import requests

# Lazy import to avoid circular dependency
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
            'Set WATSONX_API_KEY and WATSONX_PROJECT_ID environment variables.'
        )

    full_prompt = f"{system_prompt}\n\n{prompt}".strip() if system_prompt else prompt

    if _SDK_AVAILABLE:
        return _generate_via_sdk(cfg, full_prompt, max_new_tokens, temperature)
    else:
        return _generate_via_http(cfg, full_prompt, max_new_tokens, temperature)


def _generate_via_sdk(cfg, prompt: str, max_new_tokens: int, temperature: float) -> str:
    """Use ibm-watsonx-ai SDK."""
    credentials = Credentials(
        url=cfg.WATSONX_URL,
        api_key=cfg.WATSONX_API_KEY,
    )
    model = ModelInference(
        model_id=cfg.GRANITE_MODEL_ID,
        credentials=credentials,
        project_id=cfg.WATSONX_PROJECT_ID,
    )
    result = model.generate_text(
        prompt=prompt,
        params={
            GenParams.MAX_NEW_TOKENS: max_new_tokens,
            GenParams.TEMPERATURE: temperature,
            GenParams.REPETITION_PENALTY: 1.1,
        },
    )
    return result.strip()


def _generate_via_http(cfg, prompt: str, max_new_tokens: int, temperature: float) -> str:
    """Direct REST fallback when SDK is not installed."""
    token = _get_iam_token(cfg.WATSONX_API_KEY)

    url = f"{cfg.WATSONX_URL}/ml/v1/text/generation?version=2023-05-29"
    payload = {
        'model_id': cfg.GRANITE_MODEL_ID,
        'input': prompt,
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
