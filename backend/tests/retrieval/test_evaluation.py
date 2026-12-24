from __future__ import annotations

from datetime import date
from uuid import UUID

import pytest

from app.retrieval.evaluation import RetrievalCase, retrieval_metrics
from app.retrieval.types import RetrievedPassage, SearchFilters


def _passage(index: int) -> RetrievedPassage:
    return RetrievedPassage(
        chunk_id=UUID(int=index + 1),
        document_id=UUID(int=100),
        chunk_index=index,
        text="text",
        page=None,
        section=None,
        fusion_score=0.1,
        ticker="AAPL",
        company_name="Apple Inc.",
        form="10-K",
        filing_date=date(2025, 10, 31),
        fiscal_year=2025,
        accession_number="test",
    )


def test_retrieval_metrics_calculates_recall_at_k_and_mrr() -> None:
    cases = [
        RetrievalCase("one", "q1", SearchFilters(), frozenset({4, 8})),
        RetrievalCase("two", "q2", SearchFilters(), frozenset({7})),
    ]

    metrics = retrieval_metrics(
        cases,
        [[_passage(2), _passage(4)], [_passage(7)]],
        k=2,
    )

    assert metrics["recall@2"] == pytest.approx(0.75)
    assert metrics["hit_rate@2"] == 1.0
    assert metrics["precision@2"] == pytest.approx(0.5)
    assert metrics["ndcg@2"] > 0.0
    assert metrics["mrr"] == pytest.approx(0.75)


def test_retrieval_metrics_handles_cases_without_relevant_chunks() -> None:
    case = RetrievalCase("empty", "q", SearchFilters(), frozenset())

    metrics = retrieval_metrics([case], [[]], k=5)

    assert metrics["hit_rate@5"] == 0.0
    assert metrics["recall@5"] == 0.0
    assert metrics["ndcg@5"] == 0.0


def test_retrieval_metrics_rejects_non_positive_k() -> None:
    with pytest.raises(ValueError, match="k must be at least 1"):
        retrieval_metrics([], [], k=0)
