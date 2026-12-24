"""Small, explicit retrieval evaluation helpers for labeled questions."""

from __future__ import annotations

from dataclasses import dataclass
from math import log2
from statistics import mean

from app.retrieval.types import RetrievedPassage, SearchFilters


@dataclass(frozen=True, slots=True)
class RetrievalCase:
    name: str
    query: str
    filters: SearchFilters
    relevant_chunk_indexes: frozenset[int]


def retrieval_metrics(
    cases: list[RetrievalCase],
    results: list[list[RetrievedPassage]],
    *,
    k: int,
) -> dict[str, float]:
    if k < 1:
        raise ValueError("k must be at least 1")
    if len(cases) != len(results):
        raise ValueError("Each retrieval case must have one result list")
    if not cases:
        return {
            f"hit_rate@{k}": 0.0,
            f"precision@{k}": 0.0,
            f"recall@{k}": 0.0,
            f"ndcg@{k}": 0.0,
            "mrr": 0.0,
        }

    hit_rates: list[float] = []
    precisions: list[float] = []
    recalls: list[float] = []
    reciprocal_ranks: list[float] = []
    ndcgs: list[float] = []
    for case, passages in zip(cases, results, strict=True):
        retrieved = [p.chunk_index for p in passages[:k]]
        relevant_found = case.relevant_chunk_indexes.intersection(retrieved)
        hit_rates.append(float(bool(relevant_found)))
        precisions.append(len(relevant_found) / k)
        recalls.append(
            len(relevant_found) / len(case.relevant_chunk_indexes)
            if case.relevant_chunk_indexes
            else 0.0
        )
        first_rank = next(
            (rank for rank, index in enumerate(retrieved, start=1)
             if index in case.relevant_chunk_indexes),
            None,
        )
        reciprocal_ranks.append(0.0 if first_rank is None else 1.0 / first_rank)
        dcg = sum(
            1.0 / log2(rank + 1)
            for rank, index in enumerate(retrieved, start=1)
            if index in case.relevant_chunk_indexes
        )
        ideal_hits = min(len(case.relevant_chunk_indexes), k)
        ideal_dcg = sum(1.0 / log2(rank + 1) for rank in range(1, ideal_hits + 1))
        ndcgs.append(dcg / ideal_dcg if ideal_dcg else 0.0)
    return {
        f"hit_rate@{k}": mean(hit_rates),
        f"precision@{k}": mean(precisions),
        f"recall@{k}": mean(recalls),
        f"ndcg@{k}": mean(ndcgs),
        "mrr": mean(reciprocal_ranks),
    }
