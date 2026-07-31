"""Shared LLM factory — creates a ChatGroq instance with env-driven model names.

Usage:
    from agent.llm import get_llm
    model = get_llm(max_tokens=512, temperature=0)
    response = model.invoke(messages)

Environment Variables:
    GROQ_MODEL            — Primary model (default: llama-3.3-70b-versatile)
    GROQ_API_KEY          — Your Groq API key
"""

from __future__ import annotations

import logging
import os
from typing import Any

from langchain_groq import ChatGroq

logger = logging.getLogger(__name__)

_DEFAULT_MODEL = "llama-3.3-70b-versatile"


def get_llm(**kwargs: Any) -> ChatGroq:
    """Return a ChatGroq instance configured from environment variables.

    All keyword arguments (max_tokens, temperature, etc.) are forwarded
    to the ChatGroq constructor.
    """
    model_name = os.environ.get("GROQ_MODEL", _DEFAULT_MODEL)
    api_key = os.environ.get("GROQ_API_KEY")

    if not api_key:
        logger.warning("GROQ_API_KEY is not set. API calls will fail.")

    # langchain-groq might map 'max_tokens' differently, but ChatGroq usually
    # accepts max_tokens or max_tokens_to_sample depending on the version.
    # We pass **kwargs directly.
    return ChatGroq(
        model=model_name,
        api_key=api_key,
        **kwargs,
    )
