"""Liveness and database readiness endpoints."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from qdrant_client.http.exceptions import ResponseHandlingException

from app.config import settings
from app.database.session import get_engine
from app.vectorstore.qdrant import get_qdrant_client

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
def readiness() -> dict[str, str]:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable",
        ) from exc

    try:
        qdrant_ready = get_qdrant_client().collection_exists(settings.qdrant_collection)
    except (RuntimeError, ResponseHandlingException) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector search is unavailable",
        ) from exc
    if not qdrant_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Qdrant collection is not ready",
        )
    return {"status": "ready"}
