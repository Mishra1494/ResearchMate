import json
import math
import re
from collections.abc import Sequence
from typing import Any

import httpx
from fastapi import status

from app.core.exceptions import AIServiceException
from app.rag.types import RetrievedChunk
from app.services.providers.base import (
    EmbeddingProvider,
    LLMGenerationResult,
    LLMProvider,
    RerankerProvider,
    RerankResult,
)
from app.services.providers.retry import execute_with_retry

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse strict JSON or a single fenced JSON object returned by an LLM."""
    text = raw_text.strip()
    fence_match = _JSON_FENCE_RE.search(text)
    if fence_match:
        text = fence_match.group(1)

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIServiceException(
            code="INVALID_MODEL_RESPONSE",
            message="LLM returned malformed JSON output.",
            status_code=status.HTTP_502_BAD_GATEWAY,
            retryable=False,
        ) from exc

    if not isinstance(parsed, dict):
        raise AIServiceException(
            code="INVALID_MODEL_RESPONSE",
            message="LLM response must be a JSON object.",
            status_code=status.HTTP_502_BAD_GATEWAY,
            retryable=False,
        )
    return parsed


class OpenAICompatibleEmbeddingProvider(EmbeddingProvider):
    """Embedding provider calling an OpenAI-compatible /embeddings endpoint."""

    def __init__(
        self,
        *,
        provider: str,
        model: str,
        model_version: str | None,
        dimensions: int,
        base_url: str | None,
        api_key: str | None,
        timeout_seconds: float = 15.0,
        max_retries: int = 2,
    ) -> None:
        self._provider = provider
        self._model = model
        self._version = model_version
        self._dimensions = dimensions
        self._base_url = (base_url or "").rstrip("/")
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._max_retries = max_retries

    @property
    def provider_name(self) -> str:
        return self._provider

    @property
    def model_name(self) -> str:
        return self._model

    @property
    def model_version(self) -> str | None:
        return self._version

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def embed_query(self, query_text: str) -> list[float]:
        if not self._base_url or not self._api_key:
            raise AIServiceException(
                code="EMBEDDING_GENERATION_FAILED",
                message="Embedding provider credentials are not configured.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                retryable=False,
            )

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self._model,
            "input": query_text,
            "dimensions": self._dimensions,
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await execute_with_retry(
                lambda: client.post(
                    f"{self._base_url}/embeddings",
                    headers=headers,
                    json=payload,
                ),
                max_retries=self._max_retries,
                unavailable_code="EMBEDDING_GENERATION_FAILED",
                unavailable_message="Embedding service failed or is temporarily unavailable.",
            )

        body = response.json()
        try:
            vector = body["data"][0]["embedding"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AIServiceException(
                code="EMBEDDING_GENERATION_FAILED",
                message="Embedding provider returned an unexpected payload.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                retryable=False,
            ) from exc

        if not isinstance(vector, list) or len(vector) != self._dimensions:
            raise AIServiceException(
                code="EMBEDDING_GENERATION_FAILED",
                message=(
                    f"Embedding dimension mismatch: expected {self._dimensions}, "
                    f"got {len(vector) if isinstance(vector, list) else 'invalid'}."
                ),
                status_code=status.HTTP_502_BAD_GATEWAY,
                retryable=False,
            )
        return [float(x) for x in vector]


class OpenAICompatibleLLMProvider(LLMProvider):
    """LLM provider calling an OpenAI-compatible /chat/completions endpoint."""

    def __init__(
        self,
        *,
        provider: str,
        model: str,
        base_url: str | None,
        api_key: str | None,
        timeout_seconds: float = 60.0,
        max_retries: int = 2,
    ) -> None:
        self._provider = provider
        self._model = model
        self._base_url = (base_url or "").rstrip("/")
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._max_retries = max_retries

    @property
    def provider_name(self) -> str:
        return self._provider

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> LLMGenerationResult:
        if not self._base_url or not self._api_key:
            raise AIServiceException(
                code="LLM_PROVIDER_UNAVAILABLE",
                message="LLM provider credentials are not configured.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                retryable=False,
            )

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await execute_with_retry(
                lambda: client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                ),
                max_retries=self._max_retries,
                unavailable_code="LLM_PROVIDER_UNAVAILABLE",
                unavailable_message="LLM generation provider failed or is unavailable.",
                rate_limit_code="LLM_RATE_LIMITED",
            )

        body = response.json()
        try:
            raw_content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AIServiceException(
                code="INVALID_MODEL_RESPONSE",
                message="LLM provider response omitted choices[0].message.content.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                retryable=False,
            ) from exc

        if not isinstance(raw_content, str) or not raw_content.strip():
            raise AIServiceException(
                code="INVALID_MODEL_RESPONSE",
                message="LLM provider returned an empty answer.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                retryable=False,
            )

        parsed = _extract_json_object(raw_content)
        answer_text = parsed.get("answer")
        if not isinstance(answer_text, str):
            raise AIServiceException(
                code="INVALID_MODEL_RESPONSE",
                message="LLM JSON output is missing a valid 'answer' string.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                retryable=False,
            )

        cited_chunks = parsed.get("citations", [])
        if not isinstance(cited_chunks, list):
            cited_chunks = []

        usage_raw = body.get("usage")
        token_usage: dict[str, int] | None = None
        if isinstance(usage_raw, dict):
            token_usage = {
                str(k): int(v)
                for k, v in usage_raw.items()
                if isinstance(v, (int, float))
            }

        return LLMGenerationResult(
            answer_text=answer_text.strip(),
            cited_chunks=[item for item in cited_chunks if isinstance(item, dict)],
            insufficient_evidence=bool(parsed.get("insufficient_evidence", False)),
            provider=self._provider,
            model=self._model,
            token_usage=token_usage,
        )


class HttpRerankerProvider(RerankerProvider):
    """Cross-encoder HTTP reranker provider (Cohere/Jina/TEI /rerank compatible)."""

    def __init__(
        self,
        *,
        model: str,
        base_url: str | None,
        api_key: str | None,
        timeout_seconds: float = 15.0,
        max_retries: int = 1,
    ) -> None:
        self._model = model
        self._base_url = (base_url or "").rstrip("/")
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._max_retries = max_retries

    @property
    def provider_name(self) -> str:
        return "http_reranker"

    async def rerank(
        self,
        query_text: str,
        candidates: Sequence[RetrievedChunk],
        *,
        top_n: int,
    ) -> list[RerankResult]:
        if not candidates:
            return []
        if not self._base_url:
            raise AIServiceException(
                code="RETRIEVAL_FAILED",
                message="External reranker base URL is not configured.",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                retryable=False,
            )

        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        payload = {
            "model": self._model,
            "query": query_text,
            "top_n": min(top_n, len(candidates)),
            "documents": [c.content for c in candidates],
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await execute_with_retry(
                lambda: client.post(
                    f"{self._base_url}/rerank",
                    headers=headers,
                    json=payload,
                ),
                max_retries=self._max_retries,
                unavailable_code="RETRIEVAL_FAILED",
                unavailable_message="External reranker service is unavailable.",
            )

        body = response.json()
        raw_results = body.get("results")
        if not isinstance(raw_results, list):
            raise AIServiceException(
                code="RETRIEVAL_FAILED",
                message="Reranker returned an invalid payload.",
                status_code=status.HTTP_502_BAD_GATEWAY,
                retryable=False,
            )

        reranked: list[RerankResult] = []
        for item in raw_results:
            idx = item.get("index")
            score = item.get("relevance_score")
            if (
                isinstance(idx, int)
                and 0 <= idx < len(candidates)
                and isinstance(score, (int, float))
            ):
                reranked.append(RerankResult(chunk_id=candidates[idx].chunk_id, score=float(score)))
        reranked.sort(key=lambda r: r.score, reverse=True)
        return reranked[:top_n]


class LexicalFallbackReranker(RerankerProvider):
    """Deterministic lexical-overlap + RRF fallback reranker.

    Explicitly marked `is_fallback=True`: used when no dedicated cross-encoder
    reranker is configured or reachable. This heuristic is NOT equivalent to a
    neural cross-encoder reranker.
    """

    @property
    def provider_name(self) -> str:
        return "lexical_fallback"

    @property
    def is_fallback(self) -> bool:
        return True

    async def rerank(
        self,
        query_text: str,
        candidates: Sequence[RetrievedChunk],
        *,
        top_n: int,
    ) -> list[RerankResult]:
        if not candidates:
            return []

        query_tokens = set(_TOKEN_RE.findall(query_text.lower()))
        lower_query = " ".join(query_text.lower().split())

        scored: list[RerankResult] = []
        for idx, chunk in enumerate(candidates):
            chunk_tokens = set(_TOKEN_RE.findall(chunk.content.lower()))
            overlap = (
                len(query_tokens & chunk_tokens) / max(1, len(query_tokens))
                if query_tokens
                else 0.0
            )
            phrase_bonus = 0.25 if lower_query and lower_query in chunk.content.lower() else 0.0
            base_score = chunk.fusion_score if chunk.fusion_score is not None else 0.0
            # Blend normalized overlap and rank stability; deterministic tie-breaking below
            score = (0.65 * overlap) + phrase_bonus + (0.35 * math.tanh(base_score * 10.0))
            # Preserve stability for equal lexical scores via tiny deterministic decay
            score = max(0.0, score - (idx * 1e-6))
            scored.append(RerankResult(chunk_id=chunk.chunk_id, score=round(score, 6)))

        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:top_n]
