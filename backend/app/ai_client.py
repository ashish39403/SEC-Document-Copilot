"""Shared client settings for OpenAI-compatible providers."""

from openai import OpenAI

from app.config import settings


def get_openai_client() -> OpenAI:
    return OpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        timeout=60,
        max_retries=2,
    )


def load_openai_resources() -> tuple[object, object]:
    """Load SDK resource modules before retrieval starts parallel API calls."""
    client = get_openai_client()
    return client.embeddings, client.chat.completions
