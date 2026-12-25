"""Run one live, grounded-answer evaluation case against PostgreSQL and the model API."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
import uuid
from datetime import UTC, datetime

from langfuse import LangfuseSpan

from app.assistant.agent import run_document_agent
from app.assistant.deps import DocumentAgentDeps, TurnRegistry
from app.config import settings
from app.grounding.validator import GroundingValidator, prune_unreferenced_citations
from app.observability.langfuse import get_langfuse_client
from app.retrieval.retriever import DocumentRetriever

CASES = {
    "apple-2025": {
        "query": "Across Apple's 2025 10-K, what were total net sales and net income?",
        "expected_insufficient_evidence": False,
    },
    "nvidia-2025": {
        "query": "What were NVIDIA's total revenue and Data Center revenue in fiscal 2025?",
        "expected_insufficient_evidence": False,
    },
    "unsupported-company": {
        "query": "What revenue did Tesla report in its latest 10-K?",
        "expected_insufficient_evidence": True,
    },
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, required=True)
    args = parser.parse_args()
    case = CASES[args.case]
    registry = TurnRegistry()
    deps = DocumentAgentDeps(
        retriever=DocumentRetriever(),
        registry=registry,
        thread_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
    )

    started = time.perf_counter()
    langfuse = get_langfuse_client()
    report: dict[str, object] = {
        "evaluated_at": datetime.now(UTC).isoformat(),
        "case": args.case,
        "model": settings.openai_chat_model,
        "expected_insufficient_evidence": case["Expected_insufficient_evidence"],
    }
    try:
        if langfuse is None:
            answer, validation = _evaluate(deps, case["query"])
        else:
            with langfuse.start_as_current_observation(
                as_type="evaluator",
                name=f"rag-evaluation.{args.case}",
                metadata={"expected_abstention": case["expected_insufficient_evidence"]},
            ) as observation:
                answer, validation = _evaluate(deps, case["query"])
                _record_scores(
                    observation,
                    validation.ok,
                    answer.insufficient_evidence,
                    bool(case["expected_insufficient_evidence"]),
                )
    except Exception as error:
        report.update(
            {
                "passed": False,
                "error_type": type(error).__name__,
                "grounding_valid": False,
                "elapsed_seconds": round(time.perf_counter() - started, 3),
            }
        )
        print(json.dumps(report, indent=2))
        return 1

    expected_abstention = bool(case["expected_insufficient_evidence"])
    passed = validation.ok and answer.insufficient_evidence is expected_abstention
    report.update(
        {
            "passed": passed,
            "grounding_valid": validation.ok,
            "abstained": answer.insufficient_evidence,
            "citation_count": len(answer.citations),
            "retrieved_passage_count": len(registry.passages_by_chunk_id),
            "elapsed_seconds": round(time.perf_counter() - started, 3),
        }
    )
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


def _evaluate(deps: DocumentAgentDeps, query: str):
    answer = prune_unreferenced_citations(run_document_agent(query, deps))
    validation = asyncio.run(GroundingValidator().validate(answer, deps.registry))
    return answer, validation


def _record_scores(
    observation: LangfuseSpan,
    grounding_valid: bool,
    abstained: bool,
    expected_abstention: bool,
) -> None:
    abstention_correct = abstained is expected_abstention
    observation.score_trace(name="grounding_valid", value=float(grounding_valid))
    observation.score_trace(name="abstention_correct", value=float(abstention_correct))
    observation.score_trace(
        name="rag_case_passed",
        value=float(grounding_valid and abstention_correct),
    )


if __name__ == "__main__":
    raise SystemExit(main())
