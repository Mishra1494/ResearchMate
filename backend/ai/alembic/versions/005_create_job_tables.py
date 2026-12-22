"""Create ai_processing_jobs and paper_extractions tables.

Revision ID: 005_create_job_and_extraction_tables
Revises: 004_create_embedding_tables
Create Date: 2026-12-22 15:28:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "005_create_job_tables"
down_revision: str | Sequence[str] | None = "004_create_embedding_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_SCHEMA = "ai_schema"


def upgrade() -> None:
    """Create ai_processing_jobs, link processing runs, and create paper_extractions."""
    op.create_table(
        "ai_processing_jobs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("core_job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("job_type", sa.String(length=50), nullable=False),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default=sa.text("'QUEUED'"),
            nullable=False,
        ),
        sa.Column(
            "retry_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "max_retries",
            sa.Integer(),
            server_default=sa.text("3"),
            nullable=False,
        ),
        sa.Column(
            "progress",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("worker_id", sa.String(length=150), nullable=True),
        sa.Column("error_code", sa.String(length=100), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("input_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("output_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ai_processing_jobs"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            [f"{AI_SCHEMA}.ai_documents.id"],
            name="fk_ai_processing_jobs_document",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "job_type IN ("
            "'DOCUMENT_PARSING', 'DOCUMENT_CHUNKING', 'EMBEDDING_GENERATION', "
            "'KNOWLEDGE_GRAPH_BUILD', 'PAPER_ANALYSIS', 'FULL_INGESTION')",
            name="job_type",
        ),
        sa.CheckConstraint(
            "status IN ('QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name="status",
        ),
        sa.CheckConstraint(
            "retry_count >= 0",
            name="retry_count_nonnegative",
        ),
        sa.CheckConstraint(
            "max_retries >= 0",
            name="max_retries_nonnegative",
        ),
        sa.CheckConstraint(
            "progress BETWEEN 0 AND 100",
            name="progress_range",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_ai_processing_jobs_status",
        "ai_processing_jobs",
        ["status"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_ai_processing_jobs_core_job_id",
        "ai_processing_jobs",
        ["core_job_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_ai_processing_jobs_document_id",
        "ai_processing_jobs",
        ["document_id"],
        schema=AI_SCHEMA,
    )

    op.create_foreign_key(
        "fk_document_processing_runs_ai_job",
        "document_processing_runs",
        "ai_processing_jobs",
        ["ai_job_id"],
        ["id"],
        source_schema=AI_SCHEMA,
        referent_schema=AI_SCHEMA,
        ondelete="SET NULL",
    )

    op.create_table(
        "paper_extractions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("processing_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("extraction_type", sa.String(length=50), nullable=False),
        sa.Column("extracted_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_provider", sa.String(length=100), nullable=True),
        sa.Column("model_name", sa.String(length=150), nullable=True),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default=sa.text("'COMPLETED'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_paper_extractions"),
        sa.ForeignKeyConstraint(
            ["document_id"],
            [f"{AI_SCHEMA}.ai_documents.id"],
            name="fk_paper_extractions_document",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["processing_run_id"],
            [f"{AI_SCHEMA}.document_processing_runs.id"],
            name="fk_paper_extractions_processing_run",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "extraction_type IN ("
            "'RESEARCH_OBJECTIVE', 'METHODOLOGY', 'DATASET', 'EXPERIMENTAL_SETUP', "
            "'RESULTS', 'CONTRIBUTIONS', 'LIMITATIONS', 'FUTURE_WORK')",
            name="extraction_type",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
            name="status",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_paper_extractions_document_id",
        "paper_extractions",
        ["document_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_paper_extractions_processing_run_id",
        "paper_extractions",
        ["processing_run_id"],
        schema=AI_SCHEMA,
    )


def downgrade() -> None:
    """Drop paper_extractions, ai_job FK on runs, and ai_processing_jobs."""
    op.drop_index(
        "idx_paper_extractions_processing_run_id",
        table_name="paper_extractions",
        schema=AI_SCHEMA,
    )
    op.drop_index(
        "idx_paper_extractions_document_id",
        table_name="paper_extractions",
        schema=AI_SCHEMA,
    )
    op.drop_table("paper_extractions", schema=AI_SCHEMA)

    op.drop_constraint(
        "fk_document_processing_runs_ai_job",
        "document_processing_runs",
        schema=AI_SCHEMA,
        type_="foreignkey",
    )
    op.drop_index(
        "idx_ai_processing_jobs_document_id",
        table_name="ai_processing_jobs",
        schema=AI_SCHEMA,
    )
    op.drop_index(
        "idx_ai_processing_jobs_core_job_id",
        table_name="ai_processing_jobs",
        schema=AI_SCHEMA,
    )
    op.drop_index(
        "idx_ai_processing_jobs_status",
        table_name="ai_processing_jobs",
        schema=AI_SCHEMA,
    )
    op.drop_table("ai_processing_jobs", schema=AI_SCHEMA)
