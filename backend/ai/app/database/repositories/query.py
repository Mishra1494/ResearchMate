import uuid
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.chunk import DocumentChunk
from app.database.models.document import AIDocument
from app.database.models.embedding import ChunkEmbedding, EmbeddingModel
from app.database.models.retrieval import AIQueryRun, RetrievalResult
from app.rag.types import RetrievedChunk


def _resolve_paper_title(doc: AIDocument) -> str:
    """Resolve display title from document metadata or fall back cleanly to filename."""
    if isinstance(doc.metadata_, dict):
        title = doc.metadata_.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()
    return doc.original_filename


def _to_score_decimal(value: float | None) -> Decimal | None:
    if value is None:
        return None
    clamped = max(-9999.99999999, min(9999.99999999, value))
    return Decimal(f"{clamped:.8f}")


class QueryRepository:
    """Async persistence and authorized hybrid search repository over ai_schema."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def count_ready_documents(
        self,
        *,
        authorized_paper_ids: Sequence[uuid.UUID],
        paper_file_ids: Sequence[uuid.UUID] | None = None,
    ) -> int:
        """Count ingested COMPLETED documents inside the authorized scope."""
        if not authorized_paper_ids:
            return 0

        stmt = select(func.count(AIDocument.id)).where(
            AIDocument.paper_id.in_(authorized_paper_ids),
            AIDocument.document_status == "COMPLETED",
            AIDocument.active_processing_run_id.is_not(None),
        )
        if paper_file_ids:
            stmt = stmt.where(AIDocument.paper_file_id.in_(paper_file_ids))
        result = await self._session.execute(stmt)
        return int(result.scalar_one())

    async def resolve_embedding_model(
        self,
        *,
        provider: str,
        model_name: str,
        dimensions: int,
    ) -> EmbeddingModel | None:
        """Resolve an active compatible EmbeddingModel row matching dimension & cosine metric."""
        exact_stmt = (
            select(EmbeddingModel)
            .where(
                EmbeddingModel.is_active.is_(True),
                EmbeddingModel.provider == provider,
                EmbeddingModel.model_name == model_name,
                EmbeddingModel.dimensions == dimensions,
                EmbeddingModel.distance_metric == "cosine",
            )
            .order_by(EmbeddingModel.created_at.desc())
            .limit(1)
        )
        exact = (await self._session.execute(exact_stmt)).scalar_one_or_none()
        if exact is not None:
            return exact

        compat_stmt = (
            select(EmbeddingModel)
            .where(
                EmbeddingModel.is_active.is_(True),
                EmbeddingModel.dimensions == dimensions,
                EmbeddingModel.distance_metric == "cosine",
            )
            .order_by(EmbeddingModel.created_at.desc())
            .limit(1)
        )
        return (await self._session.execute(compat_stmt)).scalar_one_or_none()

    async def vector_search(
        self,
        *,
        query_vector: list[float],
        authorized_paper_ids: Sequence[uuid.UUID],
        embedding_model_id: uuid.UUID | None = None,
        paper_file_ids: Sequence[uuid.UUID] | None = None,
        section_title: str | None = None,
        top_k: int = 20,
    ) -> list[RetrievedChunk]:
        """Execute pgvector cosine similarity search strictly within authorized documents."""
        if not authorized_paper_ids or top_k <= 0:
            return []

        distance_expr = ChunkEmbedding.embedding.cosine_distance(query_vector)
        stmt = (
            select(DocumentChunk, AIDocument, distance_expr.label("distance"))
            .join(ChunkEmbedding, ChunkEmbedding.chunk_id == DocumentChunk.id)
            .join(AIDocument, AIDocument.id == DocumentChunk.document_id)
            .where(
                AIDocument.paper_id.in_(authorized_paper_ids),
                AIDocument.document_status == "COMPLETED",
                AIDocument.active_processing_run_id.is_not(None),
                DocumentChunk.processing_run_id == AIDocument.active_processing_run_id,
            )
        )
        if embedding_model_id is not None:
            stmt = stmt.where(ChunkEmbedding.embedding_model_id == embedding_model_id)
        if paper_file_ids:
            stmt = stmt.where(AIDocument.paper_file_id.in_(paper_file_ids))
        if section_title:
            stmt = stmt.where(DocumentChunk.section_title == section_title)

        stmt = stmt.order_by(distance_expr.asc(), DocumentChunk.id.asc()).limit(top_k)
        rows = (await self._session.execute(stmt)).all()

        results: list[RetrievedChunk] = []
        for chunk, doc, distance in rows:
            similarity = max(0.0, 1.0 - float(distance))
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    processing_run_id=chunk.processing_run_id,
                    paper_id=doc.paper_id,
                    paper_file_id=doc.paper_file_id,
                    paper_title=_resolve_paper_title(doc),
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    start_page=chunk.start_page,
                    end_page=chunk.end_page,
                    section_title=chunk.section_title,
                    vector_score=round(similarity, 8),
                    retrieval_method="VECTOR",
                )
            )
        return results

    async def keyword_search(
        self,
        *,
        query_text: str,
        authorized_paper_ids: Sequence[uuid.UUID],
        paper_file_ids: Sequence[uuid.UUID] | None = None,
        section_title: str | None = None,
        top_k: int = 20,
    ) -> list[RetrievedChunk]:
        """Execute PostgreSQL FTS search using the GIN index within authorized documents."""
        if not authorized_paper_ids or not query_text.strip() or top_k <= 0:
            return []

        tsvector_expr = func.to_tsvector("english", DocumentChunk.content)
        tsquery_expr = func.websearch_to_tsquery("english", query_text)
        rank_expr = func.ts_rank_cd(tsvector_expr, tsquery_expr)

        stmt = (
            select(DocumentChunk, AIDocument, rank_expr.label("kw_score"))
            .join(AIDocument, AIDocument.id == DocumentChunk.document_id)
            .where(
                AIDocument.paper_id.in_(authorized_paper_ids),
                AIDocument.document_status == "COMPLETED",
                AIDocument.active_processing_run_id.is_not(None),
                DocumentChunk.processing_run_id == AIDocument.active_processing_run_id,
                tsvector_expr.op("@@")(tsquery_expr),
            )
        )
        if paper_file_ids:
            stmt = stmt.where(AIDocument.paper_file_id.in_(paper_file_ids))
        if section_title:
            stmt = stmt.where(DocumentChunk.section_title == section_title)

        stmt = stmt.order_by(rank_expr.desc(), DocumentChunk.id.asc()).limit(top_k)
        rows = (await self._session.execute(stmt)).all()

        results: list[RetrievedChunk] = []
        for chunk, doc, kw_score in rows:
            results.append(
                RetrievedChunk(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    processing_run_id=chunk.processing_run_id,
                    paper_id=doc.paper_id,
                    paper_file_id=doc.paper_file_id,
                    paper_title=_resolve_paper_title(doc),
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    token_count=chunk.token_count,
                    start_page=chunk.start_page,
                    end_page=chunk.end_page,
                    section_title=chunk.section_title,
                    keyword_score=round(float(kw_score), 8),
                    retrieval_method="KEYWORD",
                )
            )
        return results

    async def persist_query_execution(
        self,
        *,
        query_run_id: uuid.UUID,
        core_message_id: uuid.UUID,
        workspace_id: uuid.UUID,
        requested_by: uuid.UUID,
        query_text: str,
        rewritten_query: str | None,
        embedding_model_id: uuid.UUID | None,
        llm_provider: str | None,
        llm_model: str | None,
        retrieval_config: dict[str, Any] | None,
        generation_config: dict[str, Any] | None,
        status: str,
        execution_time_ms: int,
        completed_at: datetime | None,
        ranked_chunks: Sequence[RetrievedChunk],
        selected_chunk_ids: set[uuid.UUID],
    ) -> AIQueryRun:
        """Persist AIQueryRun and associated RetrievalResult rows inside ai_schema."""
        run = AIQueryRun(
            id=query_run_id,
            core_message_id=core_message_id,
            workspace_id=workspace_id,
            requested_by=requested_by,
            query_text=query_text,
            rewritten_query=rewritten_query,
            embedding_model_id=embedding_model_id,
            llm_provider=llm_provider,
            llm_model=llm_model,
            retrieval_config=retrieval_config,
            generation_config=generation_config,
            status=status,
            execution_time_ms=execution_time_ms,
            completed_at=completed_at,
        )
        self._session.add(run)

        for rank, chunk in enumerate(ranked_chunks, start=1):
            self._session.add(
                RetrievalResult(
                    query_run_id=query_run_id,
                    chunk_id=chunk.chunk_id,
                    retrieval_method=chunk.retrieval_method,
                    vector_score=_to_score_decimal(chunk.vector_score),
                    keyword_score=_to_score_decimal(chunk.keyword_score),
                    fusion_score=_to_score_decimal(chunk.fusion_score),
                    rerank_score=_to_score_decimal(chunk.rerank_score),
                    final_rank=rank,
                    selected_for_context=chunk.chunk_id in selected_chunk_ids,
                    metadata_={
                        "paper_id": str(chunk.paper_id),
                        "paper_file_id": str(chunk.paper_file_id),
                        "start_page": chunk.start_page,
                        "section_title": chunk.section_title,
                    },
                )
            )

        await self._session.flush()
        return run
