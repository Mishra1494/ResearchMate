import logging
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from app.rag.types import ContextPassage, RetrievedChunk
from app.schemas.rag import CitationPayload

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ValidatedCitationsResult:
    """Result of verifying LLM citations against retrieved ContextPassage metadata."""

    citations: list[CitationPayload]
    rejected_count: int
    all_citations_rejected: bool


def _resolve_valid_page(claimed_page: Any, chunk: RetrievedChunk) -> int | None:
    """Validate LLM-reported page_number against authoritative chunk page boundaries."""
    if claimed_page is None:
        return chunk.start_page
    if isinstance(claimed_page, bool) or not isinstance(claimed_page, int) or claimed_page <= 0:
        return None
    if chunk.start_page is not None:
        upper = chunk.end_page if chunk.end_page is not None else chunk.start_page
        if claimed_page < chunk.start_page or claimed_page > upper:
            return None
    return claimed_page


def validate_and_build_citations(
    raw_citations: Sequence[dict[str, Any]],
    passages: Sequence[ContextPassage],
) -> ValidatedCitationsResult:
    """Verify generated citation references strictly against retrieved context passages.

    - Rejects unknown or fabricated chunk_ids not present in the context window.
    - Rejects fabricated page_numbers outside the chunk's [start_page, end_page] span.
    - Hydrates paper_id, paper_file_id, paper_title, and section strictly from DB metadata.
    - Deduplicates repeated citations of the same chunk.
    """
    passage_map: dict[UUID, RetrievedChunk] = {p.chunk.chunk_id: p.chunk for p in passages}

    verified: list[CitationPayload] = []
    seen_chunk_ids: set[UUID] = set()
    rejected_count = 0

    for item in raw_citations:
        raw_chunk_id = item.get("chunk_id") or item.get("source_chunk_id")
        if not raw_chunk_id:
            rejected_count += 1
            continue
        try:
            chunk_uuid = UUID(str(raw_chunk_id).strip())
        except (ValueError, TypeError):
            rejected_count += 1
            logger.warning("Rejected malformed cited chunk_id from LLM output.")
            continue

        chunk = passage_map.get(chunk_uuid)
        if chunk is None:
            rejected_count += 1
            logger.warning("Rejected fabricated/out-of-context chunk_id: %s", chunk_uuid)
            continue

        validated_page = _resolve_valid_page(item.get("page_number"), chunk)
        if item.get("page_number") is not None and validated_page is None:
            rejected_count += 1
            logger.warning(
                "Rejected citation for chunk %s due to invalid page_number %r (expected %s-%s)",
                chunk_uuid,
                item.get("page_number"),
                chunk.start_page,
                chunk.end_page,
            )
            continue

        if chunk_uuid in seen_chunk_ids:
            continue
        seen_chunk_ids.add(chunk_uuid)

        raw_evidence = item.get("evidence_text")
        evidence_text = (
            raw_evidence.strip()
            if isinstance(raw_evidence, str) and raw_evidence.strip()
            else chunk.content[:400].strip()
        )

        verified.append(
            CitationPayload(
                citation_number=len(verified) + 1,
                paper_id=chunk.paper_id,
                paper_file_id=chunk.paper_file_id,
                source_chunk_id=chunk.chunk_id,
                paper_title=chunk.paper_title,
                page_number=validated_page,
                section=chunk.section_title,
                evidence_text=evidence_text,
            )
        )

    all_rejected = len(raw_citations) > 0 and len(verified) == 0
    return ValidatedCitationsResult(
        citations=verified,
        rejected_count=rejected_count,
        all_citations_rejected=all_rejected,
    )
