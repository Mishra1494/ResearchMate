from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from app.database.repositories.query import QueryRepository
from app.rag.fusion import reciprocal_rank_fusion
from app.rag.types import RetrievedChunk
from app.services.providers.base import EmbeddingProvider


@dataclass(frozen=True, slots=True)
class HybridRetrievalOutput:
    """Result of executing vector and/or keyword search and fusing rankings."""

    candidates: list[RetrievedChunk]
    retrieval_method: Literal["VECTOR", "KEYWORD", "HYBRID"]
    embedding_model_id: UUID | None
    vector_hit_count: int
    keyword_hit_count: int


class HybridRetriever:
    """Coordinates pgvector dense retrieval, PostgreSQL FTS retrieval, and RRF fusion."""

    def __init__(
        self,
        *,
        query_repository: QueryRepository,
        embedding_provider: EmbeddingProvider,
    ) -> None:
        self._repo = query_repository
        self._embedder = embedding_provider

    async def retrieve(
        self,
        *,
        query_text: str,
        authorized_paper_ids: Sequence[UUID],
        paper_file_ids: Sequence[UUID] | None = None,
        section_title: str | None = None,
        vector_top_k: int = 20,
        keyword_top_k: int = 20,
        rrf_k: int = 60,
        candidate_limit: int = 15,
        use_hybrid_search: bool = True,
    ) -> HybridRetrievalOutput:
        if not authorized_paper_ids:
            return HybridRetrievalOutput(
                candidates=[],
                retrieval_method="HYBRID" if use_hybrid_search else "VECTOR",
                embedding_model_id=None,
                vector_hit_count=0,
                keyword_hit_count=0,
            )

        emb_model = await self._repo.resolve_embedding_model(
            provider=self._embedder.provider_name,
            model_name=self._embedder.model_name,
            dimensions=self._embedder.dimensions,
        )
        emb_model_id = emb_model.id if emb_model is not None else None

        query_vector = await self._embedder.embed_query(query_text)
        vector_hits = await self._repo.vector_search(
            query_vector=query_vector,
            authorized_paper_ids=authorized_paper_ids,
            embedding_model_id=emb_model_id,
            paper_file_ids=paper_file_ids,
            section_title=section_title,
            top_k=vector_top_k,
        )

        if not use_hybrid_search:
            for rank, hit in enumerate(vector_hits, start=1):
                hit.fusion_score = round(1.0 / (rrf_k + rank), 8)
            return HybridRetrievalOutput(
                candidates=vector_hits[:candidate_limit],
                retrieval_method="VECTOR",
                embedding_model_id=emb_model_id,
                vector_hit_count=len(vector_hits),
                keyword_hit_count=0,
            )

        keyword_hits = await self._repo.keyword_search(
            query_text=query_text,
            authorized_paper_ids=authorized_paper_ids,
            paper_file_ids=paper_file_ids,
            section_title=section_title,
            top_k=keyword_top_k,
        )

        fused = reciprocal_rank_fusion(
            vector_hits,
            keyword_hits,
            k=rrf_k,
            limit=candidate_limit,
        )
        return HybridRetrievalOutput(
            candidates=fused,
            retrieval_method="HYBRID",
            embedding_model_id=emb_model_id,
            vector_hit_count=len(vector_hits),
            keyword_hit_count=len(keyword_hits),
        )
