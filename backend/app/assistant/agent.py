"""One-pass, citation-grounded answer generation for SEC filing questions."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from langfuse import propagate_attributes

from app.ai_client import get_openai_client
from app.assistant.deps import DocumentAgentDeps
from app.assistant.outputs import GroundedAnswer
from app.config import settings
from app.observability.langfuse import get_langfuse_client
from app.retrieval.query_scope import infer_query_scope
from app.retrieval.types import SearchFilters, format_passages_for_agent

logger = logging.getLogger(__name__)
_INSTRUCTIONS_PATH = Path(__file__).with_name("instructions.md")
INSTRUCTIONS = _INSTRUCTIONS_PATH.read_text(encoding="utf-8")

_INSUFFICIENT_ANSWER = (
    "I couldn’t find enough filing evidence in the current corpus to answer this. "
    "Try narrowing the company, filing, or reporting period."
)


def _generate_answer(query: str, evidence: str) -> GroundedAnswer:
    response = get_openai_client().chat.completions.parse(
        model=settings.openai_chat_model,
        temperature=settings.openai_agent_temperature,
        messages=[
            {"role": "system", "content": INSTRUCTIONS},
            {
                "role": "user",
                "content": json.dumps(
                    {"question": query, "retrieved_evidence": evidence},
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
            },
        ],
        response_format=GroundedAnswer,
    )
    answer = response.choices[0].message.parsed
    if answer is None:
        raise ValueError("Answer model returned no structured answer.")
    return answer


def run_document_agent(query: str, deps: DocumentAgentDeps) -> GroundedAnswer:
    """Retrieve once, then make one structured answer call; no agent tool loop."""
    started_at = time.perf_counter()
    scope = infer_query_scope(query)
    filters = SearchFilters(ticker=scope.ticker, fiscal_years=scope.fiscal_years)

    deps.emit_status("searching", "Searching matching SEC filing passages…")
    passages = deps.retriever.search(query, filters=filters)
    deps.registry.register_many(passages)
    logger.info(
        "rag retrieval completed thread_id=%s ticker=%s fiscal_years=%s passages=%d",
        deps.thread_id,
        scope.ticker,
        scope.fiscal_years,
        len(passages),
    )
    if not passages:
        return GroundedAnswer(
            answer=_INSUFFICIENT_ANSWER,
            citations=[],
            insufficient_evidence=True,
        )

    deps.emit_status("reading", "Preparing filing evidence for the answer…")
    evidence = format_passages_for_agent(passages)
    langfuse = get_langfuse_client()
    if langfuse is None:
        answer = _generate_answer(query, evidence)
    else:
        with langfuse.start_as_current_observation(
            as_type="generation",
            name="document-copilot.answer",
            model=settings.openai_chat_model,
            input={"question": query, "passages": len(passages)},
        ):
            with propagate_attributes(
                session_id=str(deps.thread_id),
                tags=["document-copilot", "sec-rag"],
                environment=settings.langfuse_environment,
            ):
                answer = _generate_answer(query, evidence)

    logger.info(
        "rag answer generated thread_id=%s citations=%d insufficient_evidence=%s elapsed_seconds=%.2f",
        deps.thread_id,
        len(answer.citations),
        answer.insufficient_evidence,
        time.perf_counter() - started_at,
    )
    return answer
