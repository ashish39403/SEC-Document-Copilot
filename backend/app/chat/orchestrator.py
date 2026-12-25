"""Coordinates one chat turn: agent → validate → stream → persist."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterator

from app.assistant.agent import run_document_agent
from app.assistant.deps import DocumentAgentDeps, TurnRegistry
from app.assistant.outputs import GroundedAnswer
from app.auth.dependencies import CurrentUser
from app.chat.messages import text_from_parts
from app.chat.streaming import (
    stream_grounded_turn_and_persist,
    stream_error,
    stream_status,
)
from app.grounding.validator import (
    GroundingValidator,
    prune_unreferenced_citations,
)
from app.retrieval.retriever import DocumentRetriever
from app.retrieval.query_scope import infer_query_scope
from app.schemas.chat import UIMessage

logger = logging.getLogger(__name__)

MAX_VALIDATION_ATTEMPTS = 2
INSUFFICIENT_EVIDENCE_ANSWER = (
    "I couldn’t find enough filing evidence in the current corpus to answer this. "
    "Try narrowing the company, filing, or reporting period."
)


async def _yield_status_updates(
    status_queue: asyncio.Queue[tuple[str, str]],
    agent_task: asyncio.Task[GroundedAnswer],
) -> AsyncIterator[str]:
    while not agent_task.done():
        try:
            stage, message = await asyncio.wait_for(status_queue.get(), timeout=0.3)
        except TimeoutError:
            continue
        async for event in stream_status(stage, message):
            yield event

    while not status_queue.empty():
        stage, message = status_queue.get_nowait()
        async for event in stream_status(stage, message):
            yield event


async def run_turn(
    *,
    thread_id: uuid.UUID,
    user: CurrentUser,
    user_message: UIMessage,
    retriever: DocumentRetriever,
) -> AsyncIterator[str]:
    loop = asyncio.get_running_loop()
    query = text_from_parts(user_message.parts).strip()
    if not query:
        async for event in stream_error("User message is empty."):
            yield event
        return

    async for event in stream_status("analyzing", "Analyzing your question…"):
        yield event

    grounded: GroundedAnswer | None = None
    validation = None
    for attempt in range(1, MAX_VALIDATION_ATTEMPTS + 1):
        registry = TurnRegistry()
        status_queue = asyncio.Queue()

        def on_status(stage: str, message: str) -> None:
            loop.call_soon_threadsafe(status_queue.put_nowait, (stage, message))

        deps = DocumentAgentDeps(
            retriever=retriever,
            registry=registry,
            thread_id=thread_id,
            user_id=user.id,
            user_query=query,
            on_status=on_status,
        )
        agent_query = query
        if attempt > 1:
            agent_query = (
                f"{query}\n\nThe previous draft failed citation validation. "
                "Search and read the source passages again. Include only claims "
                "directly supported by those passages, or return insufficient_evidence "
                "with no citations."
            )
        agent_started_at = time.perf_counter()
        logger.info(
            "chat agent started thread_id=%s attempt=%d",
            thread_id,
            attempt,
        )
        agent_task = asyncio.create_task(
            asyncio.to_thread(run_document_agent, agent_query, deps)
        )

        async for event in _yield_status_updates(status_queue, agent_task):
            yield event

        try:
            grounded = await agent_task
        except Exception:
            logger.exception(
                "chat agent failed thread_id=%s attempt=%d elapsed_seconds=%.2f",
                thread_id,
                attempt,
                time.perf_counter() - agent_started_at,
            )
            async for event in stream_error(
                "The assistant could not complete this request. Please retry."
            ):
                yield event
            return
        logger.info(
            "chat agent completed thread_id=%s attempt=%d elapsed_seconds=%.2f",
            thread_id,
            attempt,
            time.perf_counter() - agent_started_at,
        )

        if grounded.insufficient_evidence:
            grounded = grounded.model_copy(
                update={"answer": INSUFFICIENT_EVIDENCE_ANSWER, "citations": []}
            )

        requested_scope = infer_query_scope(query)
        wrong_scope_citations = [
            citation
            for citation in grounded.citations
            if (passage := registry.passages_by_chunk_id.get(citation.chunk_id))
            and (
                (requested_scope.ticker and passage.ticker != requested_scope.ticker)
                or (
                    requested_scope.fiscal_years
                    and passage.fiscal_year not in requested_scope.fiscal_years
                )
            )
        ]
        if wrong_scope_citations:
            logger.warning(
                "chat answer citations crossed requested scope thread_id=%s ticker=%s fiscal_years=%s",
                thread_id,
                requested_scope.ticker,
                requested_scope.fiscal_years,
            )
            grounded = GroundedAnswer(
                answer=INSUFFICIENT_EVIDENCE_ANSWER,
                citations=[],
                insufficient_evidence=True,
            )

        async for event in stream_status("verifying", "Verifying citations…"):
            yield event

        grounded = prune_unreferenced_citations(grounded)
        validation_started_at = time.perf_counter()
        try:
            validation = await GroundingValidator().validate(grounded, registry)
        except Exception:
            logger.exception(
                "chat grounding validation failed thread_id=%s attempt=%d elapsed_seconds=%.2f",
                thread_id,
                attempt,
                time.perf_counter() - validation_started_at,
            )
            async for event in stream_error(
                "I couldn't verify the answer against filing evidence. Please retry."
            ):
                yield event
            return
        logger.info(
            "chat grounding validation completed thread_id=%s attempt=%d ok=%s elapsed_seconds=%.2f",
            thread_id,
            attempt,
            validation.ok,
            time.perf_counter() - validation_started_at,
        )
        if validation.ok or attempt == MAX_VALIDATION_ATTEMPTS:
            break

        async for event in stream_status(
            "retrying",
            "Could not fully verify citations; retrying with stricter grounding…",
        ):
            yield event

    if grounded is None or validation is None:
        async for event in stream_error(
            "Assistant run failed before producing an answer."
        ):
            yield event
        return

    if not validation.ok:
        logger.warning(
            "chat answer rejected after grounding validation thread_id=%s attempts=%d",
            thread_id,
            attempt,
        )
        async for event in stream_error(
            "I couldn't verify the answer against filing evidence. Please retry."
        ):
            yield event
        return

    if validation.ok:
        async for event in stream_status("streaming", "Preparing answer…"):
            yield event

    async for event in stream_grounded_turn_and_persist(
        thread_id=thread_id,
        user_id=user.id,
        user_message=user_message,
        answer=grounded,
        registry=registry,
        validation=validation,
    ):
        yield event
