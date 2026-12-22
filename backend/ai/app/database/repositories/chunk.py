import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.chunk import DocumentChunk, DocumentProcessingRun


class ChunkRepository:
    """Async repository for document processing runs and extracted text chunks."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_processing_run(self, run_id: uuid.UUID) -> DocumentProcessingRun | None:
        """Return a processing run by ID, or None."""
        stmt = select(DocumentProcessingRun).where(DocumentProcessingRun.id == run_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_chunks_for_run(self, processing_run_id: uuid.UUID) -> Sequence[DocumentChunk]:
        """Return chunks for a processing run ordered by chunk_index."""
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.processing_run_id == processing_run_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def get_chunk_by_id(self, chunk_id: uuid.UUID) -> DocumentChunk | None:
        """Return a single chunk by ID."""
        stmt = select(DocumentChunk).where(DocumentChunk.id == chunk_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_chunks_by_ids(
        self,
        chunk_ids: Sequence[uuid.UUID],
        *,
        authorized_document_ids: Sequence[uuid.UUID],
    ) -> Sequence[DocumentChunk]:
        """Fetch chunks restricted strictly to an explicit authorized document scope."""
        if not chunk_ids or not authorized_document_ids:
            return []
        stmt = select(DocumentChunk).where(
            DocumentChunk.id.in_(chunk_ids),
            DocumentChunk.document_id.in_(authorized_document_ids),
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()
