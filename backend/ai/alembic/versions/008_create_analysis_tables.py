"""Create analysis_runs and analysis_results tables.

Revision ID: 008_create_analysis_tables
Revises: 007_create_graph_tables
Create Date: 2026-12-22 15:31:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "008_create_analysis_tables"
down_revision: str | Sequence[str] | None = "007_create_graph_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_SCHEMA = "ai_schema"


def upgrade() -> None:
    """Create analysis_runs and analysis_results tables."""
    op.create_table(
        "analysis_runs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("core_job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("analysis_type", sa.String(length=50), nullable=False),
        sa.Column("research_question", sa.Text(), nullable=True),
        sa.Column("configuration", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "status",
            sa.String(length=30),
            server_default=sa.text("'QUEUED'"),
            nullable=False,
        ),
        sa.Column("model_provider", sa.String(length=100), nullable=True),
        sa.Column("model_name", sa.String(length=150), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_analysis_runs"),
        sa.CheckConstraint(
            "analysis_type IN ("
            "'PAPER_COMPARISON', 'METHODOLOGY_ANALYSIS', 'FINDING_COMPARISON', "
            "'RESEARCH_GAP_ANALYSIS', 'THEMATIC_ANALYSIS')",
            name="analysis_type",
        ),
        sa.CheckConstraint(
            "status IN ('QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name="status",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_analysis_runs_core_job_id",
        "analysis_runs",
        ["core_job_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_analysis_runs_workspace_id",
        "analysis_runs",
        ["workspace_id"],
        schema=AI_SCHEMA,
    )

    op.create_table(
        "analysis_results",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("analysis_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("result_type", sa.String(length=50), nullable=False),
        sa.Column("result_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_analysis_results"),
        sa.ForeignKeyConstraint(
            ["analysis_run_id"],
            [f"{AI_SCHEMA}.analysis_runs.id"],
            name="fk_analysis_results_analysis_run",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "result_type IN ('COMPARISON', 'THEME', 'RESEARCH_GAP', 'METHODOLOGY', 'FINDING')",
            name="result_type",
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="confidence_range",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_analysis_results_analysis_run_id",
        "analysis_results",
        ["analysis_run_id"],
        schema=AI_SCHEMA,
    )


def downgrade() -> None:
    """Drop analysis_results and analysis_runs tables."""
    op.drop_index(
        "idx_analysis_results_analysis_run_id",
        table_name="analysis_results",
        schema=AI_SCHEMA,
    )
    op.drop_table("analysis_results", schema=AI_SCHEMA)

    op.drop_index("idx_analysis_runs_workspace_id", table_name="analysis_runs", schema=AI_SCHEMA)
    op.drop_index("idx_analysis_runs_core_job_id", table_name="analysis_runs", schema=AI_SCHEMA)
    op.drop_table("analysis_runs", schema=AI_SCHEMA)
