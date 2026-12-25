"""Qdrant collection lifecycle and filtered SEC chunk vector operations."""

from __future__ import annotations

from functools import lru_cache
from uuid import UUID

from qdrant_client import QdrantClient, models

from app.config import settings
from app.database.models import DocumentChunk, SourceDocument
from app.retrieval.types import RankedChunkHit, SearchFilters


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    if not settings.qdrant_url or not settings.qdrant_api_key:
        raise RuntimeError("QDRANT_URL and QDRANT_API_KEY are required")
    return QdrantClient(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key.get_secret_value(),
        timeout=settings.qdrant_timeout_seconds,
        prefer_grpc=False,
    )


def ensure_collection() -> None:
    client = get_qdrant_client()
    name = settings.qdrant_collection
    if not client.collection_exists(name):
        client.create_collection(
            collection_name=name,
            vectors_config=models.VectorParams(
                size=settings.openai_embedding_dimensions,
                distance=models.Distance.COSINE,
            ),
        )
    else:
        info = client.get_collection(name)
        vector_config = info.config.params.vectors
        if isinstance(vector_config, dict):
            dimensions = next(iter(vector_config.values())).size
        else:
            dimensions = vector_config.size
        if dimensions != settings.openai_embedding_dimensions:
            raise RuntimeError(
                f"Qdrant collection '{name}' uses {dimensions} dimensions; "
                f"configured embeddings use {settings.openai_embedding_dimensions}"
            )

    for field_name, schema in (
        ("document_id", models.PayloadSchemaType.KEYWORD),
        ("ticker", models.PayloadSchemaType.KEYWORD),
        ("form", models.PayloadSchemaType.KEYWORD),
        ("fiscal_year", models.PayloadSchemaType.INTEGER),
    ):
        client.create_payload_index(
            collection_name=name,
            field_name=field_name,
            field_schema=schema,
            wait=True,
        )


def _query_filter(filters: SearchFilters | None) -> models.Filter | None:
    if filters is None:
        return None

    conditions: list[models.Condition] = []
    if filters.ticker:
        conditions.append(
            models.FieldCondition(
                key="ticker", match=models.MatchValue(value=filters.ticker)
            )
        )
    if filters.form:
        conditions.append(
            models.FieldCondition(
                key="form", match=models.MatchValue(value=filters.form)
            )
        )
    if filters.fiscal_years:
        conditions.append(
            models.FieldCondition(
                key="fiscal_year",
                match=models.MatchAny(any=filters.fiscal_years),
            )
        )
    return models.Filter(must=conditions) if conditions else None


def semantic_search(
    query_vector: list[float],
    *,
    limit: int,
    filters: SearchFilters | None = None,
) -> list[RankedChunkHit]:
    response = get_qdrant_client().query_points(
        collection_name=settings.qdrant_collection,
        query=query_vector,
        query_filter=_query_filter(filters),
        limit=limit,
        with_payload=False,
        with_vectors=False,
    )
    return [
        RankedChunkHit(chunk_id=UUID(str(point.id)), rank=rank, score=point.score)
        for rank, point in enumerate(response.points, start=1)
    ]


def upsert_document_chunks(
    document: SourceDocument,
    chunks: list[DocumentChunk],
    vectors: list[list[float]],
) -> None:
    if len(chunks) != len(vectors):
        raise ValueError("Each document chunk must have exactly one embedding")
    points = [
        models.PointStruct(
            id=str(chunk.id),
            vector=vector,
            payload={
                "ticker": document.ticker,
                "form": document.form,
                "fiscal_year": document.fiscal_year,
                "document_id": str(document.id),
                "accession_number": document.accession_number,
                "chunk_index": chunk.chunk_index,
                "embedding_model": document.embedding_model,
                "content_hash": document.content_hash,
            },
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]
    if points:
        get_qdrant_client().upload_points(
            collection_name=settings.qdrant_collection,
            points=points,
            batch_size=64,
            parallel=1,
            max_retries=3,
            wait=True,
        )


def document_is_indexed(document_id: UUID, expected_chunks: int) -> bool:
    result = get_qdrant_client().count(
        collection_name=settings.qdrant_collection,
        count_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchValue(value=str(document_id)),
                )
            ]
        ),
        exact=True,
    )
    return result.count == expected_chunks


def delete_points(point_ids: list[UUID]) -> None:
    if point_ids:
        get_qdrant_client().delete(
            collection_name=settings.qdrant_collection,
            points_selector=models.PointIdsList(
                points=[str(point_id) for point_id in point_ids]
            ),
            wait=True,
        )
