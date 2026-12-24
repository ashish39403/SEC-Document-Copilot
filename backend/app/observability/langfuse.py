"""Optional Langfuse client and PydanticAI tracing setup."""

from __future__ import annotations

import logging

from langfuse import Langfuse
from pydantic_ai import Agent, InstrumentationSettings

from app.config import settings

logger = logging.getLogger(__name__)
_client: Langfuse | None = None
_initialized = False


def get_langfuse_client() -> Langfuse | None:
    global _client, _initialized
    if _initialized:
        return _client

    _initialized = True
    if not settings.langfuse_public_key or not settings.langfuse_secret_key:
        logger.info("Langfuse tracing disabled because credentials are not configured")
        return None

    _client = Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
        environment=settings.langfuse_environment,
    )
    Agent.instrument_all(InstrumentationSettings(include_content=False))
    logger.info(
        "Langfuse tracing initialized environment=%s",
        settings.langfuse_environment,
    )
    return _client


def shutdown_langfuse() -> None:
    if _client is not None:
        _client.shutdown()
