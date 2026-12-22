from collections.abc import Sequence
from uuid import UUID

from app.rag.types import ContextPassage, RetrievedChunk


def estimate_chunk_tokens(chunk: RetrievedChunk) -> int:
    """Return recorded token count or a conservative word-based estimate."""
    if chunk.token_count is not None and chunk.token_count > 0:
        return chunk.token_count
    word_count = len(chunk.content.split())
    return max(1, (word_count * 4 + 2) // 3)


def build_context_passages(
    candidates: Sequence[RetrievedChunk],
    *,
    token_budget: int,
) -> list[ContextPassage]:
    """Select deduplicated passages fitting cleanly inside the token budget.

    Preserves deterministic candidate priority without truncating mid-passage,
    eliminates duplicate chunk IDs and normalized text duplicates, and keeps
    full source metadata (paper ID, file ID, page span, section).
    """
    if not candidates or token_budget <= 0:
        return []

    selected: list[ContextPassage] = []
    seen_ids: set[UUID] = set()
    seen_normalized_text: set[str] = set()
    used_tokens = 0

    for chunk in candidates:
        if chunk.chunk_id in seen_ids:
            continue
        norm_content = " ".join(chunk.content.lower().split())
        if not norm_content or norm_content in seen_normalized_text:
            continue

        est_tokens = estimate_chunk_tokens(chunk)
        # Preserve complete chunks rather than slicing passages awkwardly mid-claim
        if used_tokens + est_tokens > token_budget:
            if selected:
                continue
            # If even the single top chunk exceeds budget, skip rather than overflow
            continue

        seen_ids.add(chunk.chunk_id)
        seen_normalized_text.add(norm_content)
        used_tokens += est_tokens
        selected.append(
            ContextPassage(
                context_index=len(selected) + 1,
                chunk=chunk,
                estimated_tokens=est_tokens,
            )
        )

    return selected


def format_context_block(passages: Sequence[ContextPassage]) -> str:
    """Render selected passages inside delimited untrusted-source tags for LLM input."""
    blocks: list[str] = []
    for passage in passages:
        c = passage.chunk
        page_label = (
            f"{c.start_page}-{c.end_page}"
            if c.start_page and c.end_page and c.end_page != c.start_page
            else (str(c.start_page) if c.start_page is not None else "unknown")
        )
        section_label = c.section_title or "unspecified"
        blocks.append(
            f'<source index="{passage.context_index}" '
            f'chunk_id="{c.chunk_id}" '
            f'paper_id="{c.paper_id}" '
            f'paper_file_id="{c.paper_file_id}" '
            f'paper_title="{c.paper_title}" '
            f'page="{page_label}" '
            f'section="{section_label}">\n'
            f"{c.content}\n"
            f"</source>"
        )
    return "\n\n".join(blocks)
