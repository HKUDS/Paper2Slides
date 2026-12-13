"""Shared chat settings for the RAG, summary, planning and style stages."""

from __future__ import annotations

import logging
import os
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)

DEFAULT_LLM_MODEL = "gpt-4o-mini"


def get_llm_base_url() -> str | None:
    """An empty .env entry should leave the SDK's default URL in effect."""
    return os.getenv("RAG_LLM_BASE_URL", "").strip() or None


def create_llm_client():
    """Create the chat client without importing the SDK during CLI startup."""
    from openai import OpenAI

    return OpenAI(api_key=os.getenv("RAG_LLM_API_KEY", ""), base_url=get_llm_base_url())


def get_llm_model(default: str = DEFAULT_LLM_MODEL) -> str:
    """Use LLM_MODEL when set, preserving each stage's original default."""
    model = os.getenv("LLM_MODEL", "").strip()
    if model:
        return model

    base_url = get_llm_base_url()
    if base_url and urlsplit(base_url).hostname != "api.openai.com":
        logger.warning(
            "LLM_MODEL is unset for a custom RAG_LLM_BASE_URL. "
            "Using '%s'. Set LLM_MODEL to a model served by your endpoint.",
            default,
        )
    return default
