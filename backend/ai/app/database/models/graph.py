import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class GraphNode(Base):
    """Canonical entity node in the ResearchMate cross-paper knowledge graph."""

    __tablename__ = "graph_nodes"
    __table_args__ = (
        UniqueConstraint("node_type", "normalized_key", name="uq_graph_nodes_type_key"),
        CheckConstraint(
            "node_type IN ("
            "'CONCEPT', 'METHOD', 'MODEL', 'DATASET', "
            "'METRIC', 'AUTHOR', 'INSTITUTION', 'RESEARCH_PROBLEM')",
            name="node_type",
        ),
        CheckConstraint("BTRIM(canonical_name) <> ''", name="canonical_name_nonempty"),
        CheckConstraint("BTRIM(normalized_key) <> ''", name="normalized_key_nonempty"),
        Index("idx_graph_nodes_node_type", "node_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    node_type: Mapped[str] = mapped_column(String(50), nullable=False)
    canonical_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    normalized_key: Mapped[str] = mapped_column(String(255), nullable=False)
    properties: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class GraphEdge(Base):
    """Directed relationship connecting two canonical graph nodes."""

    __tablename__ = "graph_edges"
    __table_args__ = (
        UniqueConstraint(
            "source_node_id",
            "target_node_id",
            "relationship_type",
            name="uq_graph_edges_source_target_rel",
        ),
        CheckConstraint("source_node_id <> target_node_id", name="no_self_loop"),
        CheckConstraint("BTRIM(relationship_type) <> ''", name="relationship_type_nonempty"),
        Index("idx_graph_edges_source_node_id", "source_node_id"),
        Index("idx_graph_edges_target_node_id", "target_node_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    source_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("graph_nodes.id", name="fk_graph_edges_source_node", ondelete="CASCADE"),
        nullable=False,
    )
    target_node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("graph_nodes.id", name="fk_graph_edges_target_node", ondelete="CASCADE"),
        nullable=False,
    )
    relationship_type: Mapped[str] = mapped_column(String(100), nullable=False)
    weight: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    properties: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class GraphEvidence(Base):
    """Source chunk evidence supporting exactly one graph node or one graph edge."""

    __tablename__ = "graph_evidence"
    __table_args__ = (
        CheckConstraint(
            "(node_id IS NOT NULL AND edge_id IS NULL) OR "
            "(node_id IS NULL AND edge_id IS NOT NULL)",
            name="exactly_one_target",
        ),
        CheckConstraint("BTRIM(evidence_text) <> ''", name="evidence_text_nonempty"),
        CheckConstraint(
            "confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 1)",
            name="confidence_range",
        ),
        Index("idx_graph_evidence_node_id", "node_id"),
        Index("idx_graph_evidence_edge_id", "edge_id"),
        Index("idx_graph_evidence_document_id", "document_id"),
        Index("idx_graph_evidence_chunk_id", "chunk_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    node_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("graph_nodes.id", name="fk_graph_evidence_node", ondelete="CASCADE"),
        nullable=True,
    )
    edge_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("graph_edges.id", name="fk_graph_evidence_edge", ondelete="CASCADE"),
        nullable=True,
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai_documents.id", name="fk_graph_evidence_document", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("document_chunks.id", name="fk_graph_evidence_chunk", ondelete="CASCADE"),
        nullable=False,
    )
    evidence_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
