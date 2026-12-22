import re
import unicodedata
from dataclasses import dataclass
from typing import Protocol

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True, slots=True)
class ProcessedQuery:
    """Normalized and optionally rewritten query ready for hybrid retrieval."""

    original_text: str
    normalized_text: str
    search_text: str
    rewritten_text: str | None
    language: str


class QueryRewriter(Protocol):
    """Protocol for optional query rewriting prior to retrieval."""

    async def rewrite(self, normalized_query: str, *, language: str) -> str | None:
        """Return an optional search-optimized query without altering user intent."""


def normalize_query(raw_text: str) -> str:
    """Normalize unicode, strip control characters, and collapse whitespace."""
    cleaned = unicodedata.normalize("NFKC", raw_text)
    cleaned = _CONTROL_CHAR_RE.sub(" ", cleaned)
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned


async def process_query(
    raw_text: str,
    *,
    language: str = "en",
    rewriter: QueryRewriter | None = None,
    enable_rewriting: bool = False,
) -> ProcessedQuery:
    """Normalize a raw user question and optionally rewrite it for retrieval."""
    normalized = normalize_query(raw_text)
    rewritten: str | None = None
    if enable_rewriting and rewriter is not None and normalized:
        candidate = await rewriter.rewrite(normalized, language=language)
        if candidate:
            cleaned_candidate = normalize_query(candidate)
            if cleaned_candidate and cleaned_candidate.lower() != normalized.lower():
                rewritten = cleaned_candidate

    return ProcessedQuery(
        original_text=raw_text,
        normalized_text=normalized,
        search_text=rewritten or normalized,
        rewritten_text=rewritten,
        language=language,
    )
