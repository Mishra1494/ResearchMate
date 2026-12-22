"""Create document_processing_runs and document_chunks tables with FTS GIN index.

Revision ID: 003_create_chunk_tables
Revises: 002_create_document_tables
Create Date: 2026-12-22 15:26:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "003_create_chunk_tables"
down_revision: str | Sequence[str] | None = "002_create_document_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_SCHEMA = "ai_schema"


def upgrade() -> None:
    """Create document_processing_runs, link active_processing_run_id, and create chunks."""
    op.create_table(
        "document_processing_runs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ai_job_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("run_number", sa.Integer(), nullable=False),
        sa.Column("parser_name", sa.String(length=100), nullable=True),
        sa.Column("parser_version", sa.String(length=100), nullable=True),
        sa.Column("chunking_strategy", sa.String(length=100), nullable=True),
        sa.Column("chunk_size", sa.Integer(), nullable=True),
        sa.Column("chunk_overlap", sa.Integer(), nullable=True),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default=sa.text("'QUEUED'"),
            nullable=False,
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("processing_config", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_document_processing_runs"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            [f"{AI_SCHEMA}.ai_documents.id"],
            name="fk_document_processing_runs_document",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "document_id",
            "run_number",
            name="uq_document_processing_runs_doc_run_number",
        ),
        sa.CheckConstraint(
            "run_number > 0",
            name="run_number_positive",
        ),
        sa.CheckConstraint(
            "chunk_size IS NULL OR chunk_size > 0",
            name="chunk_size_positive",
        ),
        sa.CheckConstraint(
            "chunk_overlap IS NULL OR chunk_overlap >= 0",
            name="chunk_overlap_nonnegative",
        ),
        sa.CheckConstraint(
            "status IN ('QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name="status",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_processing_runs_document_id",
        "document_processing_runs",
        ["document_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_processing_runs_ai_job_id",
        "document_processing_runs",
        ["ai_job_id"],
        schema=AI_SCHEMA,
    )

    op.create_foreign_key(
        "fk_ai_documents_active_processing_run",
        "ai_documents",
        "document_processing_runs",
        ["active_processing_run_id"],
        ["id"],
        source_schema=AI_SCHEMA,
        referent_schema=AI_SCHEMA,
        ondelete="SET NULL",
    )

    op.create_table(
        "document_chunks",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("processing_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=True),
        sa.Column("start_page", sa.Integer(), nullable=True),
        sa.Column("end_page", sa.Integer(), nullable=True),
        sa.Column("section_title", sa.String(length=255), nullable=True),
        sa.Column("chunk_type", sa.String(length=50), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_document_chunks"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            [f"{AI_SCHEMA}.ai_documents.id"],
            name="fk_document_chunks_document",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["processing_run_id"],
            [f"{AI_SCHEMA}.document_processing_runs.id"],
            name="fk_document_chunks_processing_run",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "processing_run_id",
            "chunk_index",
            name="uq_document_chunks_run_index",
        ),
        sa.CheckConstraint("chunk_index >= 0", name="chunk_index_nonnegative"),
        sa.CheckConstraint("BTRIM(content) <> ''", name="content_nonempty"),
        sa.CheckConstraint(
            "token_count IS NULL OR token_count >= 0",
            name="token_count_nonnegative",
        ),
        sa.CheckConstraint(
            "start_page IS NULL OR start_page > 0",
            name="start_page_positive",
        ),
        sa.CheckConstraint(
            "end_page IS NULL OR (end_page > 0 AND (start_page IS NULL OR end_page >= start_page))",
            name="end_page_valid",
        ),
        sa.CheckConstraint(
            "chunk_type IS NULL OR chunk_type IN ("
            "'TITLE', 'ABSTRACT', 'INTRODUCTION', 'METHODOLOGY', "
            "'RESULTS', 'CONCLUSION', 'REFERENCES', 'GENERAL')",
            name="chunk_type",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_document_chunks_document_id",
        "document_chunks",
        ["document_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_document_chunks_processing_run_id",
        "document_chunks",
        ["processing_run_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_document_chunks_section_title",
        "document_chunks",
        ["section_title"],
        schema=AI_SCHEMA,
    )
    op.execute(
        f"""
        CREATE INDEX idx_document_chunks_fts
        ON {AI_SCHEMA}.document_chunks
        USING GIN (to_tsvector('english', content));
        """
    )


def downgrade() -> None:
    """Drop document_chunks, active_processing_run FK, and document_processing_runs."""
    op.execute(f"DROP INDEX IF EXISTS {AI_SCHEMA}.idx_document_chunks_fts;")
    op.drop_index(
        "idx_document_chunks_section_title",
        table_name="document_chunks",
        schema=AI_SCHEMA,
    )
    op.drop_index(
        "idx_document_chunks_processing_run_id",
        table_name="document_chunks",
        schema=AI_SCHEMA,
    )
    op.drop_index("idx_document_chunks_document_id", table_name="document_chunks", schema=AI_SCHEMA)
    op.drop_table("document_chunks", schema=AI_SCHEMA)

    op.drop_constraint(
        "fk_ai_documents_active_processing_run",
        "ai_documents",
        schema=AI_SCHEMA,
        type_="foreignkey",
    )
    op.drop_index(
        "idx_processing_runs_ai_job_id",
        table_name="document_processing_runs",
        schema=AI_SCHEMA,
    )
    op.drop_index(
        "idx_processing_runs_document_id",
        table_name="document_processing_runs",
        schema=AI_SCHEMA,
    )
    op.drop_table("document_processing_runs", schema=AI_SCHEMA)
