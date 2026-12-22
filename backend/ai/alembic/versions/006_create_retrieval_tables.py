"""Create ai_query_runs and retrieval_results tables.

Revision ID: 006_create_retrieval_tables
Revises: 005_create_job_and_extraction_tables
Create Date: 2026-12-22 15:29:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "006_create_retrieval_tables"
down_revision: str | Sequence[str] | None = "005_create_job_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_SCHEMA = "ai_schema"


def upgrade() -> None:
    """Create ai_query_runs and retrieval_results tables."""
    op.create_table(
        "ai_query_runs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("core_message_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column("rewritten_query", sa.Text(), nullable=True),
        sa.Column("embedding_model_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("llm_provider", sa.String(length=100), nullable=True),
        sa.Column("llm_model", sa.String(length=150), nullable=True),
        sa.Column("retrieval_config", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("generation_config", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default=sa.text("'PROCESSING'"),
            nullable=False,
        ),
        sa.Column("execution_time_ms", sa.BIGINT(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_ai_query_runs"),
        sa.ForeignKeyConstraint(
            ["embedding_model_id"],
            [f"{AI_SCHEMA}.embedding_models.id"],
            name="fk_ai_query_runs_embedding_model",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint("BTRIM(query_text) <> ''", name="query_text_nonempty"),
        sa.CheckConstraint(
            "status IN ('PROCESSING', 'COMPLETED', 'FAILED')",
            name="status",
        ),
        sa.CheckConstraint(
            "execution_time_ms IS NULL OR execution_time_ms >= 0",
            name="execution_time_nonnegative",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_ai_query_runs_core_message_id",
        "ai_query_runs",
        ["core_message_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_ai_query_runs_workspace_id",
        "ai_query_runs",
        ["workspace_id"],
        schema=AI_SCHEMA,
    )

    op.create_table(
        "retrieval_results",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("query_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("retrieval_method", sa.String(length=50), nullable=False),
        sa.Column("vector_score", sa.Numeric(precision=12, scale=8), nullable=True),
        sa.Column("keyword_score", sa.Numeric(precision=12, scale=8), nullable=True),
        sa.Column("fusion_score", sa.Numeric(precision=12, scale=8), nullable=True),
        sa.Column("rerank_score", sa.Numeric(precision=12, scale=8), nullable=True),
        sa.Column("final_rank", sa.Integer(), nullable=False),
        sa.Column(
            "selected_for_context",
            sa.Boolean(),
            server_default=sa.text("FALSE"),
            nullable=False,
        ),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_retrieval_results"),
        sa.ForeignKeyConstraint(
            ["query_run_id"],
            [f"{AI_SCHEMA}.ai_query_runs.id"],
            name="fk_retrieval_results_query_run",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["chunk_id"],
            [f"{AI_SCHEMA}.document_chunks.id"],
            name="fk_retrieval_results_chunk",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("query_run_id", "chunk_id", name="uq_retrieval_results_query_chunk"),
        sa.CheckConstraint(
            "retrieval_method IN ('VECTOR', 'KEYWORD', 'HYBRID')",
            name="retrieval_method",
        ),
        sa.CheckConstraint("final_rank > 0", name="final_rank_positive"),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_retrieval_results_query_run_id",
        "retrieval_results",
        ["query_run_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_retrieval_results_chunk_id",
        "retrieval_results",
        ["chunk_id"],
        schema=AI_SCHEMA,
    )


def downgrade() -> None:
    """Drop retrieval_results and ai_query_runs tables."""
    op.drop_index(
        "idx_retrieval_results_chunk_id",
        table_name="retrieval_results",
        schema=AI_SCHEMA,
    )
    op.drop_index(
        "idx_retrieval_results_query_run_id",
        table_name="retrieval_results",
        schema=AI_SCHEMA,
    )
    op.drop_table("retrieval_results", schema=AI_SCHEMA)

    op.drop_index("idx_ai_query_runs_workspace_id", table_name="ai_query_runs", schema=AI_SCHEMA)
    op.drop_index("idx_ai_query_runs_core_message_id", table_name="ai_query_runs", schema=AI_SCHEMA)
    op.drop_table("ai_query_runs", schema=AI_SCHEMA)
