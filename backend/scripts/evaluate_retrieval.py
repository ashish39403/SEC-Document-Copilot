"""Run the manually labeled retrieval benchmark against the local corpus."""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k", type=int, default=5, help="Metric cutoff, default 5")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    retriever = DocumentRetriever()
    results = []
    cases = []
    for case in CASES:
        started = time.perf_counter()
        passages = retriever.search(case.query, filters=case.filters, top_k=max(10, args.k))
        elapsed = time.perf_counter() - started
        results.append(passages)
        cases.append(
            {
                "name": case.name,
                "latency_seconds": round(elapsed, 3),
                "relevant_chunk_indexes": sorted(case.relevant_chunk_indexes),
                "retrieved_chunk_indexes": [p.chunk_index for p in passages[: args.k]],
                "hit": any(
                    p.chunk_index in case.relevant_chunk_indexes for p in passages[: args.k]
                ),
            }
        )

    report = {
        "evaluated_at": datetime.now(UTC).isoformat(),
        "k": args.k,
        "case_count": len(CASES),
        "metrics": retrieval_metrics(CASES, results, k=args.k),
        "cases": cases,
        "coverage_note": "Manual labels cover Apple 2025 10-K only. Add reviewed labels before using as a broad corpus score.",
    }
    output = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
        print(f"Evaluation report written to {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
