from dataclasses import dataclass
from typing import Literal
from uuid import UUID


@dataclass(slots=True)
class RetrievedChunk:
    """In-memory chunk candidate carrying authoritative DB metadata and scores."""

    chunk_id: UUID
    document_id: UUID
    processing_run_id: UUID
    paper_id: UUID
    paper_file_id: UUID
    paper_title: str
    chunk_index: int
    content: str
    token_count: int | None = None
    start_page: int | None = None
    end_page: int | None = None
    section_title: str | None = None
    vector_score: float | None = None
    keyword_score: float | None = None
    fusion_score: float | None = None
    rerank_score: float | None = None
    retrieval_method: Literal["VECTOR", "KEYWORD", "HYBRID"] = "VECTOR"


@dataclass(frozen=True, slots=True)
class ContextPassage:
    """Selected passage ready to include inside the bounded LLM context window."""

    context_index: int
    chunk: RetrievedChunk
    estimated_tokens: int
