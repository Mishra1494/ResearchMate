"""Create ai_documents and document_pages tables.

Revision ID: 002_create_document_tables
Revises: 001_initial_ai_schema
Create Date: 2026-12-22 15:25:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "002_create_document_tables"
down_revision: str | Sequence[str] | None = "001_initial_ai_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_SCHEMA = "ai_schema"


def upgrade() -> None:
    """Create shared updated_at trigger function, ai_documents, and document_pages."""
    op.execute(
        f"""
        CREATE OR REPLACE FUNCTION {AI_SCHEMA}.set_updated_at()
        RETURNS TRIGGER
        LANGUAGE plpgsql
        AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$;
        """
    )

    op.create_table(
        "ai_documents",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("paper_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("paper_file_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column(
            "storage_provider",
            sa.String(length=50),
            server_default=sa.text("'SUPABASE'"),
            nullable=False,
        ),
        sa.Column("storage_bucket", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.Text(), nullable=False),
        sa.Column("checksum_sha256", sa.CHAR(length=64), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size_bytes", sa.BIGINT(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=True),
        sa.Column("language", sa.String(length=50), nullable=True),
        sa.Column(
            "document_status",
            sa.String(length=30),
            server_default=sa.text("'REGISTERED'"),
            nullable=False,
        ),
        sa.Column("active_processing_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ai_documents"),
        sa.UniqueConstraint("paper_file_id", name="uq_ai_documents_paper_file_id"),
        sa.CheckConstraint("file_size_bytes > 0", name="file_size_positive"),
        sa.CheckConstraint(
            "page_count IS NULL OR page_count > 0",
            name="page_count_positive",
        ),
        sa.CheckConstraint(
            "char_length(BTRIM(checksum_sha256)) = 64",
            name="checksum_length",
        ),
        sa.CheckConstraint(
            "document_status IN "
            "('REGISTERED', 'PROCESSING', 'COMPLETED', 'FAILED', 'REPROCESSING')",
            name="document_status",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index("idx_ai_documents_paper_id", "ai_documents", ["paper_id"], schema=AI_SCHEMA)
    op.create_index(
        "idx_ai_documents_status",
        "ai_documents",
        ["document_status"],
        schema=AI_SCHEMA,
    )
    op.execute(
        f"""
        CREATE TRIGGER trg_ai_documents_updated_at
            BEFORE UPDATE ON {AI_SCHEMA}.ai_documents
            FOR EACH ROW
            EXECUTE FUNCTION {AI_SCHEMA}.set_updated_at();
        """
    )

    op.create_table(
        "document_pages",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column(
            "extraction_status",
            sa.String(length=30),
            server_default=sa.text("'PENDING'"),
            nullable=False,
        ),
        sa.Column("extraction_method", sa.String(length=50), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_document_pages"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            [f"{AI_SCHEMA}.ai_documents.id"],
            name="fk_document_pages_document",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("document_id", "page_number", name="uq_document_pages_doc_page"),
        sa.CheckConstraint("page_number > 0", name="page_number_positive"),
        sa.CheckConstraint(
            "extraction_status IN ('PENDING', 'COMPLETED', 'FAILED', 'SKIPPED')",
            name="extraction_status",
        ),
        sa.CheckConstraint(
            "extraction_method IS NULL OR extraction_method IN ('PYMUPDF', 'PDFPLUMBER', 'OCR')",
            name="extraction_method",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_document_pages_document_id",
        "document_pages",
        ["document_id"],
        schema=AI_SCHEMA,
    )


def downgrade() -> None:
    """Drop document_pages, ai_documents, and updated_at trigger function."""
    op.drop_index("idx_document_pages_document_id", table_name="document_pages", schema=AI_SCHEMA)
    op.drop_table("document_pages", schema=AI_SCHEMA)
    op.execute(f"DROP TRIGGER IF EXISTS trg_ai_documents_updated_at ON {AI_SCHEMA}.ai_documents;")
    op.drop_index("idx_ai_documents_status", table_name="ai_documents", schema=AI_SCHEMA)
    op.drop_index("idx_ai_documents_paper_id", table_name="ai_documents", schema=AI_SCHEMA)
    op.drop_table("ai_documents", schema=AI_SCHEMA)
    op.execute(f"DROP FUNCTION IF EXISTS {AI_SCHEMA}.set_updated_at();")
