"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router
from app.config import settings
from app.observability.langfuse import get_langfuse_client, shutdown_langfuse


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    get_langfuse_client()
    yield
    shutdown_langfuse()


def create_app() -> FastAPI:
    app = FastAPI(title="Document Copilot", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()
