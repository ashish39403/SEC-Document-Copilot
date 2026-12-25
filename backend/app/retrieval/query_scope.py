"""Extract explicit company and fiscal-year scope from an analyst question."""

from __future__ import annotations

import re
from dataclasses import dataclass

_COMPANY_ALIASES = {
    "AAPL": ("apple", "aapl"),
    "MSFT": ("microsoft", "msft"),
    "NVDA": ("nvidia", "nvda"),
}
_YEAR_RANGE_RE = re.compile(
    r"(?<!\d)(?:fy\s*)?(20\d{2})\s*(?:-|–|—|to|through)\s*(?:fy\s*)?(20\d{2})(?!\d)",
    re.IGNORECASE,
)
_YEAR_RE = re.compile(r"(?<!\d)(?:fy\s*)?(20\d{2})(?!\d)", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class QueryScope:
    ticker: str | None = None
    fiscal_years: list[int] | None = None


def infer_query_scope(query: str) -> QueryScope:
    normalized = query.casefold()
    matches = [
        ticker
        for ticker, aliases in _COMPANY_ALIASES.items()
        if any(
            re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", normalized)
            for alias in aliases
        )
    ]
    ticker = matches[0] if len(matches) == 1 else None

    years: set[int] = set()
    for start_text, end_text in _YEAR_RANGE_RE.findall(normalized):
        start, end = int(start_text), int(end_text)
        if start <= end and end - start <= 10:
            years.update(range(start, end + 1))
    years.update(int(value) for value in _YEAR_RE.findall(normalized))

    return QueryScope(ticker=ticker, fiscal_years=sorted(years) or None)
