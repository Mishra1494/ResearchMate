import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BIGINT,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AIQueryRun(Base):
    """RAG retrieval and generation execution trace tied to external Core message & workspace."""

    __tablename__ = "ai_query_runs"
    __table_args__ = (
        CheckConstraint("BTRIM(query_text) <> ''", name="query_text_nonempty"),
        CheckConstraint("status IN ('PROCESSING', 'COMPLETED', 'FAILED')", name="status"),
        CheckConstraint(
            "execution_time_ms IS NULL OR execution_time_ms >= 0",
            name="execution_time_nonnegative",
        ),
        Index("idx_ai_query_runs_core_message_id", "core_message_id"),
        Index("idx_ai_query_runs_workspace_id", "workspace_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    core_message_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    workspace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    rewritten_query: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_model_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "embedding_models.id",
            name="fk_ai_query_runs_embedding_model",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    llm_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)
    llm_model: Mapped[str | None] = mapped_column(String(150), nullable=True)
    retrieval_config: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    generation_config: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        server_default=text("'PROCESSING'"),
    )
    execution_time_ms: Mapped[int | None] = mapped_column(BIGINT, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RetrievalResult(Base):
    """Ranked chunk candidate retrieved and scored during an AI query run."""

    __tablename__ = "retrieval_results"
    __table_args__ = (
        UniqueConstraint("query_run_id", "chunk_id", name="uq_retrieval_results_query_chunk"),
        CheckConstraint(
            "retrieval_method IN ('VECTOR', 'KEYWORD', 'HYBRID')",
            name="retrieval_method",
        ),
        CheckConstraint("final_rank > 0", name="final_rank_positive"),
        Index("idx_retrieval_results_query_run_id", "query_run_id"),
        Index("idx_retrieval_results_chunk_id", "chunk_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    query_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai_query_runs.id", name="fk_retrieval_results_query_run", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("document_chunks.id", name="fk_retrieval_results_chunk", ondelete="CASCADE"),
        nullable=False,
    )
    retrieval_method: Mapped[str] = mapped_column(String(50), nullable=False)
    vector_score: Mapped[Decimal | None] = mapped_column(Numeric(12, 8), nullable=True)
    keyword_score: Mapped[Decimal | None] = mapped_column(Numeric(12, 8), nullable=True)
    fusion_score: Mapped[Decimal | None] = mapped_column(Numeric(12, 8), nullable=True)
    rerank_score: Mapped[Decimal | None] = mapped_column(Numeric(12, 8), nullable=True)
    final_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    selected_for_context: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default=text("FALSE"),
    )
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
