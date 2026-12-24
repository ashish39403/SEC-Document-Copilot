"""Track complete ingestion and embedding versions."""

from alembic import op
import sqlalchemy as sa

revision = "b2c3d4e5f6a7"
down_revision = "a1b2c3d4e5f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("source_documents", sa.Column("content_hash", sa.String(64)))
    op.add_column("source_documents", sa.Column("pipeline_version", sa.String(64)))
    op.add_column("source_documents", sa.Column("embedding_model", sa.String(255)))
    op.add_column("source_documents", sa.Column("chunked_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_column("source_documents", "chunked_at")
    op.drop_column("source_documents", "embedding_model")
    op.drop_column("source_documents", "pipeline_version")
    op.drop_column("source_documents", "content_hash")
