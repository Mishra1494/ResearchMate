import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DocumentProcessingRun(Base):
    """Execution history and configuration for each parsing/chunking attempt on a document."""

    __tablename__ = "document_processing_runs"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "run_number",
            name="uq_document_processing_runs_doc_run_number",
        ),
        CheckConstraint("run_number > 0", name="run_number_positive"),
        CheckConstraint("chunk_size IS NULL OR chunk_size > 0", name="chunk_size_positive"),
        CheckConstraint(
            "chunk_overlap IS NULL OR chunk_overlap >= 0",
            name="chunk_overlap_nonnegative",
        ),
        CheckConstraint(
            "status IN ('QUEUED', 'PROCESSING', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name="status",
        ),
        Index("idx_processing_runs_document_id", "document_id"),
        Index("idx_processing_runs_ai_job_id", "ai_job_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "ai_documents.id",
            name="fk_document_processing_runs_document",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    ai_job_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "ai_processing_jobs.id",
            name="fk_document_processing_runs_ai_job",
            ondelete="SET NULL",
            use_alter=True,
        ),
        nullable=True,
    )
    run_number: Mapped[int] = mapped_column(Integer, nullable=False)
    parser_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    parser_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    chunking_strategy: Mapped[str | None] = mapped_column(String(100), nullable=True)
    chunk_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chunk_overlap: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        server_default=text("'QUEUED'"),
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    processing_config: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )


class DocumentChunk(Base):
    """Extracted text chunk belonging to a specific document processing run."""

    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint(
            "processing_run_id",
            "chunk_index",
            name="uq_document_chunks_run_index",
        ),
        CheckConstraint("chunk_index >= 0", name="chunk_index_nonnegative"),
        CheckConstraint("BTRIM(content) <> ''", name="content_nonempty"),
        CheckConstraint("token_count IS NULL OR token_count >= 0", name="token_count_nonnegative"),
        CheckConstraint("start_page IS NULL OR start_page > 0", name="start_page_positive"),
        CheckConstraint(
            "end_page IS NULL OR (end_page > 0 AND (start_page IS NULL OR end_page >= start_page))",
            name="end_page_valid",
        ),
        CheckConstraint(
            "chunk_type IS NULL OR chunk_type IN ("
            "'TITLE', 'ABSTRACT', 'INTRODUCTION', 'METHODOLOGY', "
            "'RESULTS', 'CONCLUSION', 'REFERENCES', 'GENERAL')",
            name="chunk_type",
        ),
        Index("idx_document_chunks_document_id", "document_id"),
        Index("idx_document_chunks_processing_run_id", "processing_run_id"),
        Index("idx_document_chunks_section_title", "section_title"),
        Index(
            "idx_document_chunks_fts",
            text("to_tsvector('english', content)"),
            postgresql_using="gin",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai_documents.id", name="fk_document_chunks_document", ondelete="CASCADE"),
        nullable=False,
    )
    processing_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "document_processing_runs.id",
            name="fk_document_chunks_processing_run",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    chunk_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
