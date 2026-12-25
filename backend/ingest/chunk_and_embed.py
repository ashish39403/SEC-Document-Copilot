"""Ingest SEC filings atomically, with safe reruns and citation protection."""

import argparse
import hashlib
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database.models import (
    DocumentChunk,
    DocumentTable,
    MessageCitation,
    SourceDocument,
)
from app.database.session import get_session
from app.vectorstore.qdrant import (
    delete_points,
    document_is_indexed,
    ensure_collection,
    upsert_document_chunks,
)
from ingest.chunking import (
    ChunkRecord,
    chunk_document,
    html_path_for_accession,
    iter_all_html_paths,
)
from ingest.embeddings import embed_texts

PIPELINE_VERSION = "sec-docling-v1"


def _filing_metadata(document: SourceDocument) -> dict:
    return {
        "ticker": document.ticker,
        "cik": document.cik,
        "company_name": document.company_name,
        "form": document.form,
        "filing_date": document.filing_date.isoformat(),
        "report_date": document.report_date.isoformat()
        if document.report_date
        else None,
        "fiscal_year": document.fiscal_year,
        "accession_number": document.accession_number,
        "primary_document": document.primary_document,
        "source_url": document.source_url,
    }


def _document_tables_from_records(
    document_id: UUID, records: list[ChunkRecord]
) -> list[DocumentTable]:
    tables = {}
    for record in records:
        metadata = record.chunk_metadata
        data = metadata.get("table")
        index = metadata.get("table_index")
        if metadata.get("chunk_kind") != "table_row" or not isinstance(data, dict):
            continue
        if not isinstance(index, int) or index in tables:
            continue
        tables[index] = DocumentTable(
            document_id=document_id,
            table_index=index,
            title=data.get("title"),
            units=data.get("units"),
            markdown=data["markdown"],
            table_data=data,
            source_html_hash=data["source_html_hash"],
        )
    return list(tables.values())


def _delete_chunks(session: Session, document_id: UUID) -> None:
    chunk_ids = select(DocumentChunk.id).where(DocumentChunk.document_id == document_id)
    if session.scalar(
        select(MessageCitation.id)
        .where(MessageCitation.chunk_id.in_(chunk_ids))
        .limit(1)
    ):
        raise ValueError("Cannot reindex a filing referenced by chat citations")
    session.execute(
        delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )
    session.execute(
        delete(DocumentTable).where(DocumentTable.document_id == document_id)
    )


def _file_hash(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def ingest_document(
    session: Session, accession: str, *, force: bool = False, dry_run: bool = False
) -> int:
    document = session.scalar(
        select(SourceDocument)
        .where(SourceDocument.accession_number == accession)
        .with_for_update()
    )
    if document is None:
        raise ValueError(f"Load source metadata first for {accession}")
    path = html_path_for_accession(accession)
    digest = _file_hash(path)
    embedding_model = (
        f"{settings.openai_embedding_model}:{settings.openai_embedding_dimensions}"
    )
    if document.chunked_at and not force and not dry_run:
        if (
            document.content_hash,
            document.pipeline_version,
            document.embedding_model,
        ) == (digest, PIPELINE_VERSION, embedding_model):
            return 0
        raise ValueError(f"{accession} changed; review and use --force to reindex")

    if not document.chunked_at and not force and not dry_run:
        existing = session.scalar(
            select(DocumentChunk.id)
            .where(DocumentChunk.document_id == document.id)
            .limit(1)
        )
        if existing:
            raise ValueError(
                "Untracked chunks exist; review and use --force to reindex"
            )

    records = chunk_document(path, _filing_metadata(document))
    if not records:
        raise ValueError(f"No chunks produced for {accession}")
    if dry_run:
        return len(records)

    if document.chunked_at and not force:
        raise ValueError("Existing ingestion requires explicit reindexing")
    if force:
        _delete_chunks(session, document.id)
        session.flush()
    tables = _document_tables_from_records(document.id, records)
    session.add_all(tables)
    session.flush()
    table_ids = {table.table_index: str(table.id) for table in tables}
    for record in records:
        metadata = dict(record.chunk_metadata)
        if metadata.get("table_index") in table_ids:
            metadata["table_id"] = table_ids[metadata["table_index"]]
        session.add(
            DocumentChunk(
                document_id=document.id,
                chunk_index=record.chunk_index,
                text=record.text,
                page=record.page,
                section=record.section,
                token_count=record.token_count,
                chunk_metadata=metadata,
            )
        )
    document.content_hash = digest
    document.pipeline_version = PIPELINE_VERSION
    document.embedding_model = embedding_model
    document.chunked_at = datetime.now(UTC)
    return len(records)


def ingest_accessions(
    accessions: list[str], *, force: bool = False, dry_run: bool = False
) -> None:
    if not dry_run:
        ensure_collection()

    for accession in accessions:
        with get_session() as session:
            document = session.scalar(
                select(SourceDocument).where(
                    SourceDocument.accession_number == accession
                )
            )
            if document is None:
                raise ValueError(f"Load source metadata first for {accession}")
            old_chunk_ids = (
                list(
                    session.scalars(
                        select(DocumentChunk.id).where(
                            DocumentChunk.document_id == document.id
                        )
                    ).all()
                )
                if force
                else []
            )
            count = ingest_document(session, accession, force=force, dry_run=dry_run)
            if not dry_run:
                session.commit()
                chunks = list(
                    session.scalars(
                        select(DocumentChunk)
                        .where(DocumentChunk.document_id == document.id)
                        .order_by(DocumentChunk.chunk_index)
                    ).all()
                )
                if not chunks:
                    raise ValueError(f"No persisted chunks found for {accession}")
                if count or not document_is_indexed(document.id, len(chunks)):
                    vectors = embed_texts([chunk.text for chunk in chunks])
                    upsert_document_chunks(document, chunks, vectors)
                current_ids = {chunk.id for chunk in chunks}
                stale_ids = [
                    chunk_id
                    for chunk_id in old_chunk_ids
                    if chunk_id not in current_ids
                ]
                delete_points(stale_ids)
            print(
                f"{accession}: {count} chunks" if count else f"{accession}: unchanged"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--accession")
    target.add_argument("--all", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    accessions = (
        [number for number, _ in iter_all_html_paths()]
        if args.all
        else [args.accession]
    )
    ingest_accessions(accessions, force=args.force, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
