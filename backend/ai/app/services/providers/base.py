from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from app.rag.types import RetrievedChunk


@dataclass(frozen=True, slots=True)
class RerankResult:
    """Relevance score produced by a reranker for a specific chunk."""

    chunk_id: UUID
    score: float


@dataclass(frozen=True, slots=True)
class LLMGenerationResult:
    """Structured output returned by an LLMProvider."""

    answer_text: str
    cited_chunks: list[dict[str, Any]] = field(default_factory=list)
    insufficient_evidence: bool = False
    provider: str = ""
    model: str = ""
    token_usage: dict[str, int] | None = None


class EmbeddingProvider(ABC):
    """Provider-independent abstraction for query/document vector embeddings."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier of the embedding provider."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Identifier of the embedding model."""

    @property
    def model_version(self) -> str | None:
        """Optional embedding model version."""
        return None

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Expected fixed vector dimensionality."""

    @abstractmethod
    async def embed_query(self, query_text: str) -> list[float]:
        """Embed a single normalized query string into a fixed-dimension vector."""


class RerankerProvider(ABC):
    """Provider-independent abstraction for passage relevance reranking."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier of the reranker implementation."""

    @property
    def is_fallback(self) -> bool:
        """Return True when using a non-neural fallback instead of a cross-encoder."""
        return False

    @abstractmethod
    async def rerank(
        self,
        query_text: str,
        candidates: Sequence[RetrievedChunk],
        *,
        top_n: int,
    ) -> list[RerankResult]:
        """Return candidates ordered by descending relevance score."""


class LLMProvider(ABC):
    """Provider-independent abstraction for grounded answer generation."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier of the LLM provider."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Identifier of the LLM model."""

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> LLMGenerationResult:
        """Generate a structured grounded answer from the supplied prompts."""
