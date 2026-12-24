"""Load filing metadata from the SEC download manifest."""

import argparse
import json
from datetime import date
from pathlib import Path

from sqlalchemy import select

from app.database.models import SourceDocument
from app.database.session import get_session

DOWNLOADS = Path(__file__).resolve().parents[2] / "data" / "downloads"
COMPANY_NAMES = {
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corporation",
    "NVDA": "NVIDIA Corporation",
    "AMZN": "Amazon.com, Inc.",
    "GOOGL": "Alphabet Inc.",
}


def load_source_documents(accession: str | None = None) -> dict[str, int]:
    manifest = json.loads((DOWNLOADS / "manifest.json").read_text(encoding="utf-8"))
    filings = [
        filing
        for filing in manifest["filings"]
        if accession is None or filing["accession_number"] == accession
    ]
    if not filings:
        raise ValueError("No matching filings in the download manifest")
    counts = {"inserted": 0, "skipped": 0}
    with get_session() as session:
        for filing in filings:
            number = filing["accession_number"]
            path = (DOWNLOADS / filing["local_path"].replace("\\", "/")).resolve()
            if not path.is_relative_to(DOWNLOADS.resolve()) or not path.is_file():
                raise ValueError(f"Missing or invalid filing path for {number}")
            if session.scalar(
                select(SourceDocument.id).where(
                    SourceDocument.accession_number == number
                )
            ):
                counts["skipped"] += 1
                continue
            report_date = (
                date.fromisoformat(filing["report_date"])
                if filing.get("report_date")
                else None
            )
            session.add(
                SourceDocument(
                    ticker=filing["ticker"],
                    cik=filing["cik"],
                    company_name=COMPANY_NAMES.get(filing["ticker"]),
                    form=filing["form"],
                    filing_date=date.fromisoformat(filing["filing_date"]),
                    report_date=report_date,
                    fiscal_year=report_date.year if report_date else None,
                    accession_number=number,
                    primary_document=filing["primary_document"],
                    source_url=filing["source_url"],
                )
            )
            counts["inserted"] += 1
        session.commit()
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--accession")
    print(load_source_documents(parser.parse_args().accession))
