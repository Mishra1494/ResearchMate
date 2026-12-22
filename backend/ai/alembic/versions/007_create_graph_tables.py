"""Create graph_nodes, graph_edges, and graph_evidence tables.

Revision ID: 007_create_graph_tables
Revises: 006_create_retrieval_tables
Create Date: 2026-12-22 15:30:00+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "007_create_graph_tables"
down_revision: str | Sequence[str] | None = "006_create_retrieval_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

AI_SCHEMA = "ai_schema"


def upgrade() -> None:
    """Create knowledge graph tables in ai_schema."""
    op.create_table(
        "graph_nodes",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("node_type", sa.String(length=50), nullable=False),
        sa.Column("canonical_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("normalized_key", sa.String(length=255), nullable=False),
        sa.Column("properties", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name="pk_graph_nodes"),
        sa.UniqueConstraint("node_type", "normalized_key", name="uq_graph_nodes_type_key"),
        sa.CheckConstraint(
            "node_type IN ("
            "'CONCEPT', 'METHOD', 'MODEL', 'DATASET', "
            "'METRIC', 'AUTHOR', 'INSTITUTION', 'RESEARCH_PROBLEM')",
            name="node_type",
        ),
        sa.CheckConstraint(
            "BTRIM(canonical_name) <> ''",
            name="canonical_name_nonempty",
        ),
        sa.CheckConstraint(
            "BTRIM(normalized_key) <> ''",
            name="normalized_key_nonempty",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index("idx_graph_nodes_node_type", "graph_nodes", ["node_type"], schema=AI_SCHEMA)
    op.execute(
        f"""
        CREATE TRIGGER trg_graph_nodes_updated_at
            BEFORE UPDATE ON {AI_SCHEMA}.graph_nodes
            FOR EACH ROW
            EXECUTE FUNCTION {AI_SCHEMA}.set_updated_at();
        """
    )

    op.create_table(
        "graph_edges",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("source_node_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target_node_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relationship_type", sa.String(length=100), nullable=False),
        sa.Column("weight", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("properties", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_graph_edges"),
        sa.ForeignKeyConstraint(
            ["source_node_id"],
            [f"{AI_SCHEMA}.graph_nodes.id"],
            name="fk_graph_edges_source_node",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_node_id"],
            [f"{AI_SCHEMA}.graph_nodes.id"],
            name="fk_graph_edges_target_node",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "source_node_id",
            "target_node_id",
            "relationship_type",
            name="uq_graph_edges_source_target_rel",
        ),
        sa.CheckConstraint("source_node_id <> target_node_id", name="no_self_loop"),
        sa.CheckConstraint(
            "BTRIM(relationship_type) <> ''",
            name="relationship_type_nonempty",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_graph_edges_source_node_id",
        "graph_edges",
        ["source_node_id"],
        schema=AI_SCHEMA,
    )
    op.create_index(
        "idx_graph_edges_target_node_id",
        "graph_edges",
        ["target_node_id"],
        schema=AI_SCHEMA,
    )

    op.create_table(
        "graph_evidence",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("node_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("edge_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_text", sa.Text(), nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_graph_evidence"),
        sa.ForeignKeyConstraint(
            ["node_id"],
            [f"{AI_SCHEMA}.graph_nodes.id"],
            name="fk_graph_evidence_node",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["edge_id"],
            [f"{AI_SCHEMA}.graph_edges.id"],
            name="fk_graph_evidence_edge",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            [f"{AI_SCHEMA}.ai_documents.id"],
            name="fk_graph_evidence_document",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["chunk_id"],
            [f"{AI_SCHEMA}.document_chunks.id"],
            name="fk_graph_evidence_chunk",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "(node_id IS NOT NULL AND edge_id IS NULL) OR "
            "(node_id IS NULL AND edge_id IS NOT NULL)",
            name="exactly_one_target",
        ),
        sa.CheckConstraint(
            "BTRIM(evidence_text) <> ''",
            name="evidence_text_nonempty",
        ),
        sa.CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="confidence_range",
        ),
        schema=AI_SCHEMA,
    )
    op.create_index("idx_graph_evidence_node_id", "graph_evidence", ["node_id"], schema=AI_SCHEMA)
    op.create_index("idx_graph_evidence_edge_id", "graph_evidence", ["edge_id"], schema=AI_SCHEMA)
    op.create_index(
        "idx_graph_evidence_document_id",
        "graph_evidence",
        ["document_id"],
        schema=AI_SCHEMA,
    )
    op.create_index("idx_graph_evidence_chunk_id", "graph_evidence", ["chunk_id"], schema=AI_SCHEMA)


def downgrade() -> None:
    """Drop graph_evidence, graph_edges, and graph_nodes."""
    op.drop_index("idx_graph_evidence_chunk_id", table_name="graph_evidence", schema=AI_SCHEMA)
    op.drop_index("idx_graph_evidence_document_id", table_name="graph_evidence", schema=AI_SCHEMA)
    op.drop_index("idx_graph_evidence_edge_id", table_name="graph_evidence", schema=AI_SCHEMA)
    op.drop_index("idx_graph_evidence_node_id", table_name="graph_evidence", schema=AI_SCHEMA)
    op.drop_table("graph_evidence", schema=AI_SCHEMA)

    op.drop_index("idx_graph_edges_target_node_id", table_name="graph_edges", schema=AI_SCHEMA)
    op.drop_index("idx_graph_edges_source_node_id", table_name="graph_edges", schema=AI_SCHEMA)
    op.drop_table("graph_edges", schema=AI_SCHEMA)

    op.execute(f"DROP TRIGGER IF EXISTS trg_graph_nodes_updated_at ON {AI_SCHEMA}.graph_nodes;")
    op.drop_index("idx_graph_nodes_node_type", table_name="graph_nodes", schema=AI_SCHEMA)
    op.drop_table("graph_nodes", schema=AI_SCHEMA)
