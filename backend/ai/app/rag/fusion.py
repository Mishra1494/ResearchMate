from collections.abc import Sequence
from uuid import UUID

from app.rag.types import RetrievedChunk


def reciprocal_rank_fusion(
    vector_hits: Sequence[RetrievedChunk],
    keyword_hits: Sequence[RetrievedChunk],
    *,
    k: int = 60,
    limit: int = 15,
) -> list[RetrievedChunk]:
    """Combine dense vector and PostgreSQL FTS rankings using Reciprocal Rank Fusion.

    Raw similarity scores and ts_rank scores live on incompatible scales; RRF fuses
    ordinal ranks instead: sum(1 / (k + rank)) with deterministic tie-breaking.
    """
    if limit <= 0:
        return []

    by_id: dict[UUID, RetrievedChunk] = {}
    scores: dict[UUID, float] = {}
    seen_vector: set[UUID] = set()
    seen_keyword: set[UUID] = set()

    for rank, hit in enumerate(vector_hits, start=1):
        seen_vector.add(hit.chunk_id)
        scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + (1.0 / (k + rank))
        if hit.chunk_id not in by_id:
            by_id[hit.chunk_id] = RetrievedChunk(
                chunk_id=hit.chunk_id,
                document_id=hit.document_id,
                processing_run_id=hit.processing_run_id,
                paper_id=hit.paper_id,
                paper_file_id=hit.paper_file_id,
                paper_title=hit.paper_title,
                chunk_index=hit.chunk_index,
                content=hit.content,
                token_count=hit.token_count,
                start_page=hit.start_page,
                end_page=hit.end_page,
                section_title=hit.section_title,
                vector_score=hit.vector_score,
                keyword_score=hit.keyword_score,
                retrieval_method="VECTOR",
            )

    for rank, hit in enumerate(keyword_hits, start=1):
        seen_keyword.add(hit.chunk_id)
        scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + (1.0 / (k + rank))
        existing = by_id.get(hit.chunk_id)
        if existing is None:
            by_id[hit.chunk_id] = RetrievedChunk(
                chunk_id=hit.chunk_id,
                document_id=hit.document_id,
                processing_run_id=hit.processing_run_id,
                paper_id=hit.paper_id,
                paper_file_id=hit.paper_file_id,
                paper_title=hit.paper_title,
                chunk_index=hit.chunk_index,
                content=hit.content,
                token_count=hit.token_count,
                start_page=hit.start_page,
                end_page=hit.end_page,
                section_title=hit.section_title,
                vector_score=hit.vector_score,
                keyword_score=hit.keyword_score,
                retrieval_method="KEYWORD",
            )
        else:
            existing.keyword_score = hit.keyword_score
            existing.retrieval_method = "HYBRID"

    fused: list[RetrievedChunk] = []
    for chunk_id, chunk in by_id.items():
        chunk.fusion_score = round(scores[chunk_id], 8)
        if chunk_id in seen_vector and chunk_id in seen_keyword:
            chunk.retrieval_method = "HYBRID"
        fused.append(chunk)

    fused.sort(
        key=lambda c: (
            -(c.fusion_score or 0.0),
            -(c.vector_score or 0.0),
            -(c.keyword_score or 0.0),
            str(c.chunk_id),
        )
    )
    return fused[:limit]
