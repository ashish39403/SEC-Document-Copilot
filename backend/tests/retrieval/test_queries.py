from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from app.retrieval import queries
from app.retrieval.queries import build_full_text_search_sql, full_text_search
from app.retrieval.types import RankedChunkHit, SearchFilters

ID_A = UUID("00000000-0000-0000-0000-000000000001")
ID_B = UUID("00000000-0000-0000-0000-000000000002")


def test_build_full_text_search_sql_with_filters() -> None:
    sql = build_full_text_search_sql(SearchFilters(ticker="NVDA"))
    assert "plainto_tsquery('english', :query_text)" in sql
    assert "dc.search_vector @@ query" in sql
    assert "sd.ticker = :ticker" in sql


def test_semantic_search_uses_qdrant_with_filters(monkeypatch) -> None:
    session = MagicMock()
    expected = [
        RankedChunkHit(chunk_id=ID_A, rank=1, score=0.91),
        RankedChunkHit(chunk_id=ID_B, rank=2, score=0.82),
    ]
    calls = {}

    def fake_qdrant_search(query_vector, *, limit, filters):
        calls.update(query_vector=query_vector, limit=limit, filters=filters)
        return expected

    monkeypatch.setattr(queries, "qdrant_semantic_search", fake_qdrant_search)
    filters = SearchFilters(ticker="AAPL", fiscal_years=[2021, 2022], form="10-K")

    hits = queries.semantic_search(session, [0.1, 0.2, 0.3], limit=2, filters=filters)

    assert hits == expected
    assert calls == {
        "query_vector": [0.1, 0.2, 0.3],
        "limit": 2,
        "filters": filters,
    }


def test_full_text_search_maps_rows_to_hits() -> None:
    session = MagicMock()
    session.execute.return_value.all.return_value = [
        SimpleNamespace(id=ID_B, score=0.55),
    ]

    hits = full_text_search(session, "data center demand", limit=1)

    assert len(hits) == 1
    assert hits[0].chunk_id == ID_B
    assert hits[0].score == pytest.approx(0.55)
