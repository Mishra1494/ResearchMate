"""Create embedding_models and chunk_embeddings tables with HNSW pgvector index.

Revision ID: 004_create_embedding_tables
Revises: 003_create_chunk_tables
Create Date: 2026-12-22 15:27:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

from alembic import op
from app.core.config import get_settings

revision: str = "004_create_embedding_tables"
down_revision: str | Sequence[str] | None = "003_create_chunk_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_SCHEMA = "ai_schema"


def upgrade() -> None:
    """Create embedding_models and chunk_embeddings using pgvector in extensions schema."""
    dimensions = get_settings().embedding_dimensions

    op.create_table(
        "embedding_models",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("model_name", sa.String(length=150), nullable=False),
        sa.Column("model_version", sa.String(length=100), nullable=True),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column(
            "distance_metric",
            sa.String(length=30),
            server_default=sa.text("'cosine'"),
            nullable=False,
        ),
        sa.Column(
            "is_active",
            sa.Boolean(),
            server_default=sa.text("TRUE"),
            nullable=False,
        ),
        sa.Column("configuration", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_embedding_models"),
        sa.CheckConstraint("dimensions > 0", name="dimensions_positive"),
        sa.CheckConstraint(
            "distance_metric IN ('cosine', 'l2', 'inner_product')",
            name="distance_metric",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_embedding_models_active",
        "embedding_models",
        ["is_active"],
        schema=AI_SCHEMA,
    )
    op.execute(
        f"""
        CREATE UNIQUE INDEX uq_embedding_models_identity
        ON {AI_SCHEMA}.embedding_models (provider, model_name, COALESCE(model_version, ''));
        """
    )

    op.create_table(
        "chunk_embeddings",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("embedding_model_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("embedding", Vector(dimensions), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_chunk_embeddings"),
        sa.ForeignKeyConstraint(
            ["chunk_id"],
            [f"{AI_SCHEMA}.document_chunks.id"],
            name="fk_chunk_embeddings_chunk",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["embedding_model_id"],
            [f"{AI_SCHEMA}.embedding_models.id"],
            name="fk_chunk_embeddings_embedding_model",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "chunk_id",
            "embedding_model_id",
            name="uq_chunk_embeddings_chunk_model",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_chunk_embeddings_model_id",
        "chunk_embeddings",
        ["embedding_model_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_chunk_embeddings_chunk_id",
        "chunk_embeddings",
        ["chunk_id"],
        schema=AI_SCHEMA,
    )
    op.execute(
        f"""
        CREATE INDEX idx_chunk_embeddings_hnsw
        ON {AI_SCHEMA}.chunk_embeddings
        USING hnsw (embedding extensions.vector_cosine_ops);
        """
    )


def downgrade() -> None:
    """Drop chunk_embeddings and embedding_models."""
    op.execute(f"DROP INDEX IF EXISTS {AI_SCHEMA}.idx_chunk_embeddings_hnsw;")
    op.drop_index("idx_chunk_embeddings_chunk_id", table_name="chunk_embeddings", schema=AI_SCHEMA)
    op.drop_index("idx_chunk_embeddings_model_id", table_name="chunk_embeddings", schema=AI_SCHEMA)
    op.drop_table("chunk_embeddings", schema=AI_SCHEMA)

    op.execute(f"DROP INDEX IF EXISTS {AI_SCHEMA}.uq_embedding_models_identity;")
    op.drop_index("idx_embedding_models_active", table_name="embedding_models", schema=AI_SCHEMA)
    op.drop_table("embedding_models", schema=AI_SCHEMA)
