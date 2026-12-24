"""OpenAI embedding generation for document chunks."""

from __future__ import annotations

from openai import APIConnectionError, APIStatusError, OpenAI

from app.ai_client import get_openai_client
from app.config import settings
from app.database.models.constants import EMBEDDING_DIMENSIONS

EMBED_BATCH_SIZE = 100


def _client() -> OpenAI:
    return get_openai_client()


def embed_texts(
    texts: list[str], *, batch_size: int = EMBED_BATCH_SIZE
) -> list[list[float]]:
    if not texts:
        return []

    if batch_size < 1:
        raise ValueError("batch_size must be positive")
    expected_dims = settings.openai_embedding_dimensions
    if expected_dims != EMBEDDING_DIMENSIONS:
        raise ValueError("Embedding dimensions must match the database schema")
    client = _client()
    vectors: list[list[float]] = []

    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        try:
            response = client.embeddings.create(
                input=batch,
                model=settings.openai_embedding_model,
                dimensions=expected_dims,
            )
        except (APIConnectionError, APIStatusError) as exc:
            raise RuntimeError(
                f"OpenAI embedding request failed ({type(exc).__name__}); "
                "check API credentials, quota and connectivity"
            ) from None
        ordered = sorted(response.data, key=lambda item: item.index)
        if [item.index for item in ordered] != list(range(len(batch))):
            raise ValueError("Embedding response has missing or duplicate indexes")
        for item in ordered:
            embedding = item.embedding
            if len(embedding) != expected_dims:
                raise ValueError(
                    f"Expected embedding dimension {expected_dims}, got {len(embedding)}"
                )
            vectors.append(embedding)

    return vectors
