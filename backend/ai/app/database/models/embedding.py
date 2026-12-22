import uuid
from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import get_settings
from app.core.database import Base

DEFAULT_EMBEDDING_DIMENSIONS = get_settings().embedding_dimensions


class EmbeddingModel(Base):
    """Registry of embedding model providers, versions, dimensions, and distance metrics."""

    __tablename__ = "embedding_models"
    __table_args__ = (
        CheckConstraint("dimensions > 0", name="dimensions_positive"),
        CheckConstraint(
            "distance_metric IN ('cosine', 'l2', 'inner_product')",
            name="distance_metric",
        ),
        Index(
            "uq_embedding_models_identity",
            "provider",
            "model_name",
            text("COALESCE(model_version, '')"),
            unique=True,
        ),
        Index("idx_embedding_models_active", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    model_name: Mapped[str] = mapped_column(String(150), nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    dimensions: Mapped[int] = mapped_column(Integer, nullable=False)
    distance_metric: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        server_default=text("'cosine'"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("TRUE"),
    )
    configuration: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class ChunkEmbedding(Base):
    """pgvector representation generated for a document chunk under a specific embedding model."""

    __tablename__ = "chunk_embeddings"
    __table_args__ = (
        UniqueConstraint(
            "chunk_id",
            "embedding_model_id",
            name="uq_chunk_embeddings_chunk_model",
        ),
        Index("idx_chunk_embeddings_model_id", "embedding_model_id"),
        Index("idx_chunk_embeddings_chunk_id", "chunk_id"),
        Index(
            "idx_chunk_embeddings_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "extensions.vector_cosine_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("document_chunks.id", name="fk_chunk_embeddings_chunk", ondelete="CASCADE"),
        nullable=False,
    )
    embedding_model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "embedding_models.id",
            name="fk_chunk_embeddings_embedding_model",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )
    embedding: Mapped[list[float]] = mapped_column(
        Vector(DEFAULT_EMBEDDING_DIMENSIONS),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
