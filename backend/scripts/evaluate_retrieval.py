"""Evaluate hybrid retrieval on a small manually labeled Apple 2025 set."""

from __future__ import annotations

import json

from app.retrieval.evaluation import RetrievalCase, retrieval_metrics
from app.retrieval.retriever import DocumentRetriever
from app.retrieval.types import SearchFilters

CASES = [
    RetrievalCase(
        name="apple_2025_sales_by_category",
        query=(
            "Across Apple's 10-K, what was total net sales and how did "
            "product categories contribute?"
        ),
        filters=SearchFilters(ticker="AAPL", form="10-K", fiscal_years=[2025]),
        relevant_chunk_indexes=frozenset({10}),
    ),
    RetrievalCase(
        name="apple_2025_iphone_sales_driver",
        query="Why did iPhone net sales increase during 2025?",
        filters=SearchFilters(ticker="AAPL", form="10-K", fiscal_years=[2025]),
        relevant_chunk_indexes=frozenset({171}),
    ),
]


def main() -> None:
    retriever = DocumentRetriever()
    results = [
        retriever.search(case.query, filters=case.filters, top_k=10)
        for case in CASES
    ]
    report = {
        "cases": [
            {
                "name": case.name,
                "relevant_chunk_indexes": sorted(case.relevant_chunk_indexes),
                "retrieved_chunk_indexes": [p.chunk_index for p in passages],
                "hit": any(
                    p.chunk_index in case.relevant_chunk_indexes for p in passages
                ),
            }
            for case, passages in zip(CASES, results, strict=True)
        ],
        "metrics": retrieval_metrics(CASES, results, k=5),
        "note": "Labels cover the currently ingested Apple 2025 10-K only.",
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
