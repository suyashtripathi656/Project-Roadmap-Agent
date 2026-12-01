"""Shared LLM factory — creates a ChatGroq instance with env-driven model names.

Supports automatic fallback: if the primary model fails, retries once with
the fallback model so the app stays available during model transitions.

Usage:
    from agent.llm import get_llm
    model = get_llm(max_tokens=512, temperature=0)
    response = model.invoke(messages)

Environment Variables:
    GROQ_API_KEY          — Your Groq API key
    GROQ_MODEL            — Primary model (default: openai/gpt-oss-120b)
    GROQ_MODEL_FALLBACK   — Fallback model (default: openai/gpt-oss-20b)
"""

from __future__ import annotations

import logging
import os
from typing import Any

from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

_DEFAULT_MODEL = "openai/gpt-oss-120b"
_DEFAULT_FALLBACK_MODEL = "openai/gpt-oss-20b"


def _resolve_api_key(api_key_env: str = "GROQ_API_KEY") -> str | None:
    """Resolve a Groq API key from the requested env var, falling back to GROQ_API_KEY."""
    api_key = os.environ.get(api_key_env)
    if not api_key and api_key_env != "GROQ_API_KEY":
        api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        logger.warning("%s (and GROQ_API_KEY) is not set. API calls will fail.", api_key_env)
    return api_key


def get_llm(api_key_env: str = "GROQ_API_KEY", **kwargs: Any) -> ChatGroq:
    """Return a ChatGroq instance configured from environment variables.

    All keyword arguments (max_tokens, temperature, etc.) are forwarded
    to the ChatGroq constructor.
    """
    model_name = os.environ.get("GROQ_MODEL", _DEFAULT_MODEL)
    api_key = _resolve_api_key(api_key_env)

    return ChatGroq(
        model=model_name,
        api_key=api_key,
        **kwargs,
    )


def get_fallback_llm(api_key_env: str = "GROQ_API_KEY", **kwargs: Any) -> ChatGroq:
    """Return a ChatGroq instance using the fallback model.

    Used by invoke_with_fallback() when the primary model fails.
    """
    model_name = os.environ.get("GROQ_MODEL_FALLBACK", _DEFAULT_FALLBACK_MODEL)
    api_key = _resolve_api_key(api_key_env)

    return ChatGroq(
        model=model_name,
        api_key=api_key,
        **kwargs,
    )


def invoke_with_fallback(messages: list, **kwargs: Any):
    """Invoke the primary model; if it fails, retry once with the fallback.

    Returns the LLM response object. Raises if both models fail.

    kwargs are forwarded to get_llm() / get_fallback_llm() (max_tokens,
    temperature, etc.).
    """
    primary = get_llm(**kwargs)
    try:
        return primary.invoke(messages)
    except Exception as exc:
        primary_model = os.environ.get("GROQ_MODEL", _DEFAULT_MODEL)
        fallback_model = os.environ.get(
            "GROQ_MODEL_FALLBACK", _DEFAULT_FALLBACK_MODEL,
        )
        logger.warning(
            "Primary model %s failed (%s). Retrying with fallback %s...",
            primary_model, exc, fallback_model,
        )
        fallback = get_fallback_llm(**kwargs)
        return fallback.invoke(messages)
