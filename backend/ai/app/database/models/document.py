import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BIGINT,
    CHAR,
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


class AIDocument(Base):
    """AI-side registration of a specific Core PDF version (external paper_file_id)."""

    __tablename__ = "ai_documents"
    __table_args__ = (
        UniqueConstraint("paper_file_id", name="uq_ai_documents_paper_file_id"),
        CheckConstraint("file_size_bytes > 0", name="file_size_positive"),
        CheckConstraint("page_count IS NULL OR page_count > 0", name="page_count_positive"),
        CheckConstraint("char_length(BTRIM(checksum_sha256)) = 64", name="checksum_length"),
        CheckConstraint(
            "document_status IN ("
            "'REGISTERED', 'PROCESSING', 'COMPLETED', 'FAILED', 'REPROCESSING')",
            name="document_status",
        ),
        Index("idx_ai_documents_paper_id", "paper_id"),
        Index("idx_ai_documents_status", "document_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    paper_file_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default=text("'SUPABASE'"),
    )
    storage_bucket: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BIGINT, nullable=False)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language: Mapped[str | None] = mapped_column(String(50), nullable=True)
    document_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        server_default=text("'REGISTERED'"),
    )
    active_processing_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "document_processing_runs.id",
            name="fk_ai_documents_active_processing_run",
            ondelete="SET NULL",
            use_alter=True,
        ),
        nullable=True,
    )
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)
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


class DocumentPage(Base):
    """Extracted text and parser metadata for an individual PDF page."""

    __tablename__ = "document_pages"
    __table_args__ = (
        UniqueConstraint("document_id", "page_number", name="uq_document_pages_doc_page"),
        CheckConstraint("page_number > 0", name="page_number_positive"),
        CheckConstraint(
            "extraction_status IN ('PENDING', 'COMPLETED', 'FAILED', 'SKIPPED')",
            name="extraction_status",
        ),
        CheckConstraint(
            "extraction_method IS NULL OR extraction_method IN ('PYMUPDF', 'PDFPLUMBER', 'OCR')",
            name="extraction_method",
        ),
        Index("idx_document_pages_document_id", "document_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai_documents.id", name="fk_document_pages_document", ondelete="CASCADE"),
        nullable=False,
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    extraction_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        server_default=text("'PENDING'"),
    )
    extraction_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
