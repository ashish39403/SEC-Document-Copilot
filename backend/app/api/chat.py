"""FastAPI routes for chat threads and stubbed streaming."""

from __future__ import annotations

import json
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.auth.dependencies import CurrentUser, get_current_user
from app.chat.messages import extract_last_user_message
from app.chat.orchestrator import run_turn
from app.database.chats import (
    create_thread,
    delete_thread,
    list_threads,
    load_messages,
    require_thread_access,
)
from app.database.documents import get_chunk_context
from app.database.models import DocumentChunk
from app.database.session import get_session
from app.retrieval.retriever import DocumentRetriever
from app.schemas.chat import (
    AnswerResponse,
    CitationPayload,
    CitationContextChunk,
    CitationContextResponse,
    CitationContextTable,
    CreateThreadRequest,
    MessageHistoryResponse,
    StreamRequest,
    ThreadListResponse,
    ThreadResponse,
)

router = APIRouter(prefix="/chat", tags=["chat"])


def _chunk_role(
    chunk: DocumentChunk,
    anchor: DocumentChunk,
) -> Literal["previous", "anchor", "next"]:
    if chunk.id == anchor.id:
        return "anchor"
    if chunk.chunk_index < anchor.chunk_index:
        return "previous"
    return "next"


def citation_context_response(
    chunks: list[DocumentChunk],
    *,
    anchor_chunk_id: uuid.UUID,
) -> CitationContextResponse:
    anchor = next(chunk for chunk in chunks if chunk.id == anchor_chunk_id)
    document = anchor.document
    return CitationContextResponse(
        anchor_chunk_id=anchor.id,
        document_id=anchor.document_id,
        ticker=document.ticker,
        company_name=document.company_name,
        form=document.form,
        filing_date=document.filing_date,
        source_url=document.source_url,
        table=_table_context_from_chunk(anchor),
        chunks=[
            CitationContextChunk(
                chunk_id=chunk.id,
                chunk_index=chunk.chunk_index,
                role=_chunk_role(chunk, anchor),
                text=chunk.text,
                page=chunk.page,
                section=chunk.section,
            )
            for chunk in chunks
        ],
    )


def _table_context_from_chunk(chunk: DocumentChunk) -> CitationContextTable | None:
    metadata = chunk.chunk_metadata or {}
    if metadata.get("chunk_kind") != "table_row":
        return None
    table_data = metadata.get("table")
    if not isinstance(table_data, dict):
        return None
    return CitationContextTable(
        table_index=table_data["table_index"],
        title=table_data.get("title"),
        units=table_data.get("units"),
        markdown=table_data["markdown"],
        table_data=table_data,
    )


def load_citation_context(
    chunk_id: uuid.UUID,
    radius: int,
) -> CitationContextResponse | None:
    with get_session() as session:
        chunks = get_chunk_context(session, chunk_id, radius)
        if chunks is None:
            return None
        return citation_context_response(chunks, anchor_chunk_id=chunk_id)


@router.get("/threads")
async def get_threads(
    user: CurrentUser = Depends(get_current_user),
) -> ThreadListResponse:
    threads = await run_in_threadpool(list_threads, user)
    return ThreadListResponse(threads=threads)


@router.post("/threads")
async def post_thread(
    body: CreateThreadRequest,
    user: CurrentUser = Depends(get_current_user),
) -> ThreadResponse:
    return await run_in_threadpool(create_thread, user, title=body.title)


@router.get("/threads/{thread_id}/messages")
async def get_thread_messages(
    thread_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
) -> MessageHistoryResponse:
    messages = await run_in_threadpool(load_messages, thread_id, user)
    return MessageHistoryResponse(messages=messages)


@router.get("/citations/{chunk_id}/context")
async def get_citation_context(
    chunk_id: uuid.UUID,
    radius: int = Query(default=1, ge=0, le=3),
    _user: CurrentUser = Depends(get_current_user),
) -> CitationContextResponse:
    context = await run_in_threadpool(load_citation_context, chunk_id, radius)
    if context is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Citation chunk not found",
        )
    return context


@router.delete("/threads/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_thread_route(
    thread_id: uuid.UUID,
    user: CurrentUser = Depends(get_current_user),
) -> None:
    await run_in_threadpool(delete_thread, thread_id, user)


@router.post("/stream")
async def post_stream(
    body: StreamRequest,
    user: CurrentUser = Depends(get_current_user),
) -> StreamingResponse:
    await run_in_threadpool(require_thread_access, body.thread_id, user)
    user_message = extract_last_user_message(body.messages)

    retriever = DocumentRetriever()
    return StreamingResponse(
        run_turn(
            thread_id=body.thread_id,
            user=user,
            user_message=user_message,
            retriever=retriever,
        ),
        media_type="text/event-stream",
    )


@router.post("/answer", response_model=AnswerResponse)
async def post_answer(
    body: StreamRequest,
    user: CurrentUser = Depends(get_current_user),
) -> AnswerResponse:
    """Return a completed grounded turn as JSON for clients and Swagger tests."""
    await run_in_threadpool(require_thread_access, body.thread_id, user)
    user_message = extract_last_user_message(body.messages)
    answer_parts: list[str] = []
    citations: list[CitationPayload] = []

    async for event in run_turn(
        thread_id=body.thread_id,
        user=user,
        user_message=user_message,
        retriever=DocumentRetriever(),
    ):
        payload = json.loads(event.removeprefix("data: ").strip())
        if payload.get("type") == "error":
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=payload.get("errorText", "Assistant could not answer."),
            )
        if payload.get("type") == "text-delta":
            answer_parts.append(payload["delta"])
        if payload.get("type") == "data-citation":
            citations.append(CitationPayload.model_validate(payload["data"]))

    return AnswerResponse(
        thread_id=body.thread_id,
        answer="".join(answer_parts).strip(),
        citations=sorted(citations, key=lambda citation: citation.citation_index),
    )
