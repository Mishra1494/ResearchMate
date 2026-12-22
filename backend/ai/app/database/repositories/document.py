import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.document import AIDocument, DocumentPage


class DocumentRepository:
    """Async repository for AI-side PDF registrations and extracted document pages."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, document_id: uuid.UUID) -> AIDocument | None:
        """Return an AIDocument by its primary UUID, or None."""
        stmt = select(AIDocument).where(AIDocument.id == document_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_paper_file_id(self, paper_file_id: uuid.UUID) -> AIDocument | None:
        """Return the AIDocument registered for an external Core paper_file_id."""
        stmt = select(AIDocument).where(AIDocument.paper_file_id == paper_file_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_paper_id(self, paper_id: uuid.UUID) -> Sequence[AIDocument]:
        """List all AI document versions registered for an external Core paper_id."""
        stmt = (
            select(AIDocument)
            .where(AIDocument.paper_id == paper_id)
            .order_by(AIDocument.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def list_pages(self, document_id: uuid.UUID) -> Sequence[DocumentPage]:
        """Return extracted pages for a document ordered by page_number."""
        stmt = (
            select(DocumentPage)
            .where(DocumentPage.document_id == document_id)
            .order_by(DocumentPage.page_number.asc())
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def add(self, document: AIDocument) -> AIDocument:
        """Stage a new AIDocument in the current session and flush defaults."""
        self._session.add(document)
        await self._session.flush()
        return document
