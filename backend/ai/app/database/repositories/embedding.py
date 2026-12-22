import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.embedding import ChunkEmbedding, EmbeddingModel


class EmbeddingRepository:
    """Async repository for embedding model registry and chunk vector records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_model_by_id(self, model_id: uuid.UUID) -> EmbeddingModel | None:
        """Return an EmbeddingModel by UUID."""
        stmt = select(EmbeddingModel).where(EmbeddingModel.id == model_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_active_models(self) -> Sequence[EmbeddingModel]:
        """Return all active embedding model configurations."""
        stmt = (
            select(EmbeddingModel)
            .where(EmbeddingModel.is_active.is_(True))
            .order_by(EmbeddingModel.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def get_chunk_embedding(
        self,
        chunk_id: uuid.UUID,
        embedding_model_id: uuid.UUID,
    ) -> ChunkEmbedding | None:
        """Return the embedding vector row for a given chunk and model."""
        stmt = select(ChunkEmbedding).where(
            ChunkEmbedding.chunk_id == chunk_id,
            ChunkEmbedding.embedding_model_id == embedding_model_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
