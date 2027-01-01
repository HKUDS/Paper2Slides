"""Shared chat settings for the RAG, summary, planning and style stages."""

from __future__ import annotations

import logging
import os
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)

DEFAULT_LLM_MODEL = "gpt-4o-mini"
XINDU_BASE_URL = "https://xindu.xyz/v1"


def use_xindu() -> bool:
    return os.getenv("RAG_LLM_PROVIDER", "").strip().lower() == "xindu"


def get_llm_base_url() -> str | None:
    """An empty .env entry should leave the SDK's default URL in effect."""
    if use_xindu():
        return XINDU_BASE_URL
    return os.getenv("RAG_LLM_BASE_URL", "").strip() or None


def get_llm_api_key(base_url: str | None) -> str:
    """Keep the gateway key paired with its endpoint, including for library callers."""
    if not use_xindu():
        return os.getenv("RAG_LLM_API_KEY", "").strip()
    if (base_url or "").rstrip("/") != XINDU_BASE_URL:
        raise ValueError("Pass an explicit API key when overriding the Xindu endpoint.")
    key = os.getenv("XINDU_API_KEY", "").strip()
    if not key:
        raise ValueError("Set XINDU_API_KEY to use Xindu.")
    return key


def create_llm_client():
    """Create the chat client without importing the SDK during CLI startup."""
    from openai import OpenAI

    base_url = get_llm_base_url()
    return OpenAI(api_key=get_llm_api_key(base_url), base_url=base_url)


def get_llm_model(default: str = DEFAULT_LLM_MODEL) -> str:
    """Use LLM_MODEL when set, preserving each stage's original default."""
    model = os.getenv("LLM_MODEL", "").strip()
    if model:
        return model
    if use_xindu():
        return "gpt-6.3-astra"

    base_url = get_llm_base_url()
    if base_url and urlsplit(base_url).hostname != "api.openai.com":
        logger.warning(
            "LLM_MODEL is unset for a custom RAG_LLM_BASE_URL. "
            "Using '%s'. Set LLM_MODEL to a model served by your endpoint.",
            default,
        )
    return default
