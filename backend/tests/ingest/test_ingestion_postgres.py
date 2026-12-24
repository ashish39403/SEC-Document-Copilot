from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import settings
from app.database.models import (
    ChatMessage,
    ChatThread,
    DocumentChunk,
    MessageCitation,
    MessageRole,
    SourceDocument,
    User,
)
from app.database.session import get_engine
from ingest.chunk_and_embed import ingest_document
from ingest.chunking import ChunkRecord

pytestmark = pytest.mark.integration


def test_ingestion_rerun_and_failed_reindex_are_atomic(monkeypatch, tmp_path) -> None:
    url = make_url(settings.sqlalchemy_database_url)
    if url.host not in ("localhost", "127.0.0.1") or url.port != 5433:
        pytest.fail("Use the local Docker database on port 5433")
    source = tmp_path / "filing.htm"
    source.write_text("<html>Test filing</html>", encoding="utf-8")
    record = ChunkRecord(0, "Revenue increased.", None, "Results", 2, {})
    monkeypatch.setattr(
        "ingest.chunk_and_embed.html_path_for_accession", lambda _: source
    )
    monkeypatch.setattr(
        "ingest.chunk_and_embed.chunk_document", lambda *a, **kw: [record]
    )
    monkeypatch.setattr(
        "ingest.chunk_and_embed.embed_texts", lambda texts: [[1.0] + [0.0] * 1535]
    )

    with get_engine().connect() as connection:
        transaction = connection.begin()
        try:
            with Session(
                bind=connection, join_transaction_mode="create_savepoint"
            ) as session:
                accession = uuid4().hex
                document = SourceDocument(
                    ticker="TEST",
                    cik="0000000001",
                    form="10-K",
                    filing_date=date.today(),
                    accession_number=accession,
                    primary_document="test.htm",
                    source_url="https://example.com",
                )
                session.add(document)
                session.commit()
                assert ingest_document(session, accession) == 1
                session.commit()
                assert ingest_document(session, accession) == 0

                def fail_embeddings(_):
                    raise RuntimeError("provider unavailable")

                monkeypatch.setattr(
                    "ingest.chunk_and_embed.embed_texts", fail_embeddings
                )
                with pytest.raises(RuntimeError, match="provider unavailable"):
                    ingest_document(session, accession, force=True)
                session.rollback()
                chunk = session.scalar(
                    select(DocumentChunk).where(
                        DocumentChunk.document_id == document.id
                    )
                )
                assert chunk is not None

                user = User(email=f"{uuid4()}@example.com", password_hash="test")
                thread = ChatThread(owner=user)
                message = ChatMessage(
                    thread=thread, role=MessageRole.ASSISTANT, sequence=0
                )
                session.add(message)
                session.flush()
                session.add(
                    MessageCitation(
                        message_id=message.id,
                        chunk_id=chunk.id,
                        citation_index=1,
                        excerpt=chunk.text,
                        ticker="TEST",
                        form="10-K",
                        filing_date=date.today(),
                    )
                )
                session.commit()
                with pytest.raises(ValueError, match="referenced by chat citations"):
                    ingest_document(session, accession, force=True)
                session.rollback()
                assert (
                    session.scalar(
                        select(func.count())
                        .select_from(DocumentChunk)
                        .where(DocumentChunk.document_id == document.id)
                    )
                    == 1
                )
        finally:
            transaction.rollback()
