import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.processing_job import AIProcessingJob


class AIJobRepository:
    """Async repository for Python-owned AI processing execution records."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, job_id: uuid.UUID) -> AIProcessingJob | None:
        """Return an AI processing job by internal UUID."""
        stmt = select(AIProcessingJob).where(AIProcessingJob.id == job_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_core_job_id(self, core_job_id: uuid.UUID) -> Sequence[AIProcessingJob]:
        """Return AI jobs correlated to an external Core processing job UUID."""
        stmt = (
            select(AIProcessingJob)
            .where(AIProcessingJob.core_job_id == core_job_id)
            .order_by(AIProcessingJob.created_at.desc())
        )
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def add(self, job: AIProcessingJob) -> AIProcessingJob:
        """Stage a new AIProcessingJob and flush database defaults."""
        self._session.add(job)
        await self._session.flush()
        return job
