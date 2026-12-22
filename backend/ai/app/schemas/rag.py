from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class QueryInput(BaseModel):
    """User question payload received from Core Backend."""

    text: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="en", min_length=2, max_length=20)

    @field_validator("text")
    @classmethod
    def _must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Query text must not be empty.")
        return stripped


class QueryScope(BaseModel):
    """Workspace-authorized paper scope resolved by Java Core before calling Python AI."""

    type: Literal["WORKSPACE", "SELECTED_PAPERS"] = "WORKSPACE"
    paper_ids: list[UUID] = Field(default_factory=list)
    paper_file_ids: list[UUID] | None = None
    section_title: str | None = Field(default=None, max_length=255)


class RetrievalOptions(BaseModel):
    """Configurable per-request retrieval overrides."""

    top_k: int | None = Field(default=None, ge=1, le=50)
    vector_top_k: int | None = Field(default=None, ge=1, le=100)
    keyword_top_k: int | None = Field(default=None, ge=1, le=100)
    rrf_k: int | None = Field(default=None, ge=1, le=1000)
    use_hybrid_search: bool = True
    use_reranking: bool = True
    use_query_rewriting: bool | None = None
    min_similarity: float | None = Field(default=None, ge=0.0, le=1.0)


class GenerationOptions(BaseModel):
    """Configurable per-request LLM generation overrides."""

    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=64, le=8192)


class RAGQueryRequest(BaseModel):
    """Internal RAG query request contract aligned with 01-core-ai-service-api.md."""

    request_id: UUID
    user_id: UUID
    workspace_id: UUID
    conversation_id: UUID
    core_message_id: UUID
    query: QueryInput
    scope: QueryScope
    retrieval_options: RetrievalOptions = Field(default_factory=RetrievalOptions)
    generation_options: GenerationOptions = Field(default_factory=GenerationOptions)


class AnswerPayload(BaseModel):
    """Structured generated answer text."""

    text: str
    evidence_grounded: bool = True


class CitationPayload(BaseModel):
    """Verifiable source citation mapped back to a concrete retrieved chunk and PDF version."""

    citation_number: int = Field(ge=1)
    paper_id: UUID
    paper_file_id: UUID
    source_chunk_id: UUID
    paper_title: str
    page_number: int | None = Field(default=None, ge=1)
    section: str | None = None
    evidence_text: str


class RetrievalMetadata(BaseModel):
    """Execution telemetry describing hybrid retrieval and context selection."""

    retrieval_method: Literal["VECTOR", "KEYWORD", "HYBRID", "NONE"]
    retrieved_chunks: int = Field(ge=0)
    reranked_chunks: int = Field(ge=0)
    context_chunks: int = Field(ge=0)
    reranking_applied: bool = False
    reranker_fallback_used: bool = False
    rewritten_query: str | None = None
    execution_time_ms: int = Field(ge=0)


class ModelMetadata(BaseModel):
    """Model and prompt metadata used for query generation."""

    provider: str | None = None
    model: str | None = None
    prompt_version: str
    token_usage: dict[str, int] | None = None


class RAGQueryData(BaseModel):
    """Response payload returned by POST /internal/v1/queries."""

    query_id: UUID
    status: Literal["COMPLETED", "INSUFFICIENT_EVIDENCE"]
    insufficient_evidence_reason: str | None = None
    answer: AnswerPayload
    citations: list[CitationPayload] = Field(default_factory=list)
    retrieval_metadata: RetrievalMetadata
    model_metadata: ModelMetadata
    created_at: datetime
