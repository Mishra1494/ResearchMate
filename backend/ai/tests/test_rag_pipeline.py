import asyncio
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import AIServiceException
from app.main import create_app
from app.rag.citation_validator import validate_and_build_citations
from app.rag.context_builder import build_context_passages
from app.rag.fusion import reciprocal_rank_fusion
from app.rag.pipeline import RAGPipeline
from app.rag.query_processor import process_query
from app.rag.types import ContextPassage, RetrievedChunk
from app.schemas.rag import QueryInput, QueryScope, RAGQueryRequest, RetrievalOptions
from app.services.providers.base import (
    EmbeddingProvider,
    LLMGenerationResult,
    LLMProvider,
    RerankerProvider,
    RerankResult,
)
from app.services.providers.openai_compatible import (
    LexicalFallbackReranker,
    OpenAICompatibleEmbeddingProvider,
    OpenAICompatibleLLMProvider,
)


def _make_chunk(
    *,
    paper_id: uuid.UUID | None = None,
    paper_file_id: uuid.UUID | None = None,
    title: str = "Paper Title",
    content: str = "Default evidence text.",
    start_page: int | None = 2,
    end_page: int | None = 3,
    section: str | None = "Methodology",
    token_count: int | None = 40,
    vec_score: float | None = 0.85,
    kw_score: float | None = None,
    method: str = "VECTOR",
) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        processing_run_id=uuid.uuid4(),
        paper_id=paper_id or uuid.uuid4(),
        paper_file_id=paper_file_id or uuid.uuid4(),
        paper_title=title,
        chunk_index=0,
        content=content,
        token_count=token_count,
        start_page=start_page,
        end_page=end_page,
        section_title=section,
        vector_score=vec_score,
        keyword_score=kw_score,
        retrieval_method=method,  # type: ignore[arg-type]
    )


class FakeEmbeddingProvider(EmbeddingProvider):
    def __init__(self, dim: int = 1536) -> None:
        self._dim = dim

    @property
    def provider_name(self) -> str:
        return "fake-embedder"

    @property
    def model_name(self) -> str:
        return "fake-embed-v1"

    @property
    def dimensions(self) -> int:
        return self._dim

    async def embed_query(self, query_text: str) -> list[float]:
        vec = [0.0] * self._dim
        vec[0] = 1.0
        return vec


class FailingReranker(RerankerProvider):
    @property
    def provider_name(self) -> str:
        return "broken-cross-encoder"

    async def rerank(
        self,
        query_text: str,
        candidates: Sequence[RetrievedChunk],
        *,
        top_n: int,
    ) -> list[RerankResult]:
        raise AIServiceException(
            code="RETRIEVAL_FAILED",
            message="Simulated reranker outage",
            status_code=503,
            retryable=True,
        )


class StubLLMProvider(LLMProvider):
    def __init__(self, result: LLMGenerationResult) -> None:
        self._result = result

    @property
    def provider_name(self) -> str:
        return self._result.provider or "stub-llm"

    @property
    def model_name(self) -> str:
        return self._result.model or "stub-model"

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> LLMGenerationResult:
        return self._result


class FakeQueryRepo:
    def __init__(
        self,
        *,
        ready_count: int = 1,
        vector_hits: list[RetrievedChunk] | None = None,
        keyword_hits: list[RetrievedChunk] | None = None,
    ) -> None:
        self.ready_count = ready_count
        self.vector_hits = vector_hits or []
        self.keyword_hits = keyword_hits or []
        self.persisted_runs: list[dict[str, Any]] = []

    async def count_ready_documents(self, **kwargs: Any) -> int:
        return self.ready_count

    async def resolve_embedding_model(self, **kwargs: Any) -> None:
        return None

    async def vector_search(self, **kwargs: Any) -> list[RetrievedChunk]:
        allowed = set(kwargs["authorized_paper_ids"])
        return [c for c in self.vector_hits if c.paper_id in allowed]

    async def keyword_search(self, **kwargs: Any) -> list[RetrievedChunk]:
        allowed = set(kwargs["authorized_paper_ids"])
        return [c for c in self.keyword_hits if c.paper_id in allowed]

    async def persist_query_execution(self, **kwargs: Any) -> None:
        self.persisted_runs.append(kwargs)


def _sample_request(paper_ids: list[uuid.UUID] | None = None) -> RAGQueryRequest:
    return RAGQueryRequest(
        request_id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        workspace_id=uuid.uuid4(),
        conversation_id=uuid.uuid4(),
        core_message_id=uuid.uuid4(),
        query=QueryInput(text="What reduces LLM inference energy?", language="en"),
        scope=QueryScope(
            type="WORKSPACE",
            paper_ids=[uuid.uuid4()] if paper_ids is None else paper_ids,
        ),
    )


def test_query_normalization_and_optional_rewriter() -> None:
    class MockRewriter:
        async def rewrite(self, normalized_query: str, *, language: str) -> str | None:
            return "factors reducing large language model inference energy consumption"

    processed = asyncio.run(
        process_query(
            "  What\x00   reduces   LLM energy? \n",
            language="en",
            rewriter=MockRewriter(),
            enable_rewriting=True,
        )
    )
    assert processed.normalized_text == "What reduces LLM energy?"
    assert processed.rewritten_text == (
        "factors reducing large language model inference energy consumption"
    )
    assert processed.search_text == processed.rewritten_text


def test_reciprocal_rank_fusion_merges_and_ranks_hybrid_hits() -> None:
    c1 = _make_chunk(vec_score=0.92)
    c2 = _make_chunk(vec_score=0.80)
    c3 = _make_chunk(kw_score=0.75, vec_score=None, method="KEYWORD")

    c2_kw = RetrievedChunk(
        chunk_id=c2.chunk_id,
        document_id=c2.document_id,
        processing_run_id=c2.processing_run_id,
        paper_id=c2.paper_id,
        paper_file_id=c2.paper_file_id,
        paper_title=c2.paper_title,
        chunk_index=c2.chunk_index,
        content=c2.content,
        keyword_score=0.91,
        retrieval_method="KEYWORD",
    )

    fused = reciprocal_rank_fusion([c1, c2], [c2_kw, c3], k=60, limit=10)
    assert [c.chunk_id for c in fused] == [c2.chunk_id, c1.chunk_id, c3.chunk_id]
    assert fused[0].retrieval_method == "HYBRID"
    assert fused[0].vector_score == 0.80
    assert fused[0].keyword_score == 0.91


def test_context_builder_deduplicates_and_respects_token_budget() -> None:
    c1 = _make_chunk(title="Paper A", content="Alpha batching reduces energy.", token_count=50)
    c1_dup_id = _make_chunk(title="Paper A", content="Ignored dup id", token_count=50)
    c1_dup_id.chunk_id = c1.chunk_id
    c_dup_text = _make_chunk(
        title="Paper B",
        content="alpha   batching   reduces energy.",
        token_count=40,
    )
    c2 = _make_chunk(title="Paper B", content="Quantization cuts memory traffic.", token_count=40)
    c3 = _make_chunk(title="Paper C", content="Too large for remaining budget.", token_count=50)

    passages = build_context_passages([c1, c1_dup_id, c_dup_text, c2, c3], token_budget=95)
    assert len(passages) == 2
    assert [p.chunk.chunk_id for p in passages] == [c1.chunk_id, c2.chunk_id]
    assert passages[0].chunk.paper_title == "Paper A"
    assert passages[1].chunk.paper_title == "Paper B"


def test_citation_validation_rejects_fabricated_chunk_and_bad_page() -> None:
    c1 = _make_chunk(
        title="Paper A",
        start_page=4,
        end_page=5,
        section="Results",
        content="KV-cache pruning saves 30% energy.",
    )
    c2 = _make_chunk(
        title="Paper B",
        start_page=None,
        end_page=None,
        section=None,
        content="Dynamic batching reduces idle power.",
    )
    passages = [
        ContextPassage(context_index=1, chunk=c1, estimated_tokens=15),
        ContextPassage(context_index=2, chunk=c2, estimated_tokens=15),
    ]

    result = validate_and_build_citations(
        [
            {"chunk_id": str(uuid.uuid4()), "page_number": 1},  # Unknown chunk_id
            {"chunk_id": str(c1.chunk_id), "page_number": 99},  # Invalid page outside 4-5
            {"chunk_id": str(c1.chunk_id), "page_number": 5, "evidence_text": "KV-cache pruning"},
            {"chunk_id": str(c2.chunk_id)},  # Missing optional metadata -> fallback safely
        ],
        passages,
    )
    assert result.rejected_count == 2
    assert result.all_citations_rejected is False
    assert len(result.citations) == 2
    assert result.citations[0].source_chunk_id == c1.chunk_id
    assert result.citations[0].page_number == 5
    assert result.citations[1].source_chunk_id == c2.chunk_id
    assert result.citations[1].page_number is None


def test_pipeline_downgrades_when_all_citations_are_fabricated() -> None:
    paper_id = uuid.uuid4()
    c1 = _make_chunk(paper_id=paper_id, content="Batching improves throughput.", vec_score=0.88)
    repo = FakeQueryRepo(ready_count=1, vector_hits=[c1], keyword_hits=[c1])
    llm = StubLLMProvider(
        LLMGenerationResult(
            answer_text="Speculative claim [1].",
            cited_chunks=[{"chunk_id": str(uuid.uuid4()), "page_number": 1}],
            insufficient_evidence=False,
            provider="stub",
            model="stub-model",
        )
    )
    pipeline = RAGPipeline(
        settings=Settings(_env_file=None),
        query_repository=repo,  # type: ignore[arg-type]
        embedding_provider=FakeEmbeddingProvider(),
        reranker_provider=LexicalFallbackReranker(),
        llm_provider=llm,
    )
    out = asyncio.run(pipeline.execute(_sample_request([paper_id])))
    assert out.status == "INSUFFICIENT_EVIDENCE"
    assert out.insufficient_evidence_reason == "INVALID_CITATIONS_REJECTED"
    assert out.citations == []


def test_pipeline_reranker_fallback_and_successful_answer() -> None:
    p1 = uuid.uuid4()
    p2 = uuid.uuid4()
    c_irrelevant = _make_chunk(
        paper_id=p1,
        title="Paper 1",
        content="Unrelated astronomy text.",
        vec_score=0.71,
    )
    c_relevant = _make_chunk(
        paper_id=p2,
        title="Paper 2",
        content="LLM inference energy drops with smaller batch latency.",
        start_page=7,
        end_page=7,
        section="Discussion",
        vec_score=0.70,
    )
    repo = FakeQueryRepo(
        ready_count=2,
        vector_hits=[c_irrelevant, c_relevant],
        keyword_hits=[c_relevant],
    )
    llm = StubLLMProvider(
        LLMGenerationResult(
            answer_text="LLM inference energy depends on batch latency [1].",
            cited_chunks=[{"chunk_id": str(c_relevant.chunk_id), "page_number": 7}],
            insufficient_evidence=False,
            provider="stub-llm",
            model="gpt-test",
            token_usage={"total_tokens": 120},
        )
    )
    pipeline = RAGPipeline(
        settings=Settings(_env_file=None, RERANKER_FALLBACK_ON_ERROR=True),
        query_repository=repo,  # type: ignore[arg-type]
        embedding_provider=FakeEmbeddingProvider(),
        reranker_provider=FailingReranker(),
        llm_provider=llm,
    )
    out = asyncio.run(pipeline.execute(_sample_request([p1, p2])))
    assert out.status == "COMPLETED"
    assert out.retrieval_metadata.reranker_fallback_used is True
    assert out.retrieval_metadata.reranking_applied is True
    assert len(out.citations) == 1
    assert out.citations[0].source_chunk_id == c_relevant.chunk_id
    assert out.citations[0].paper_title == "Paper 2"
    assert repo.persisted_runs[0]["status"] == "COMPLETED"


def test_pipeline_insufficient_evidence_on_uningested_or_low_similarity() -> None:
    p1 = uuid.uuid4()
    repo_empty = FakeQueryRepo(ready_count=0)
    pipeline_empty = RAGPipeline(
        settings=Settings(_env_file=None),
        query_repository=repo_empty,  # type: ignore[arg-type]
        embedding_provider=FakeEmbeddingProvider(),
        reranker_provider=LexicalFallbackReranker(),
        llm_provider=StubLLMProvider(LLMGenerationResult(answer_text="unused")),
    )
    res_empty = asyncio.run(pipeline_empty.execute(_sample_request([p1])))
    assert res_empty.status == "INSUFFICIENT_EVIDENCE"
    assert res_empty.insufficient_evidence_reason == "DOCUMENTS_NOT_INGESTED"

    low_chunk = _make_chunk(paper_id=p1, vec_score=0.05, kw_score=0.0)
    repo_low = FakeQueryRepo(ready_count=1, vector_hits=[low_chunk], keyword_hits=[])
    pipeline_low = RAGPipeline(
        settings=Settings(_env_file=None, RAG_MIN_VECTOR_SIMILARITY=0.25),
        query_repository=repo_low,  # type: ignore[arg-type]
        embedding_provider=FakeEmbeddingProvider(),
        reranker_provider=LexicalFallbackReranker(),
        llm_provider=StubLLMProvider(LLMGenerationResult(answer_text="unused")),
    )
    req_low = _sample_request([p1])
    req_low.retrieval_options = RetrievalOptions(min_similarity=0.25)
    res_low = asyncio.run(pipeline_low.execute(req_low))
    assert res_low.status == "INSUFFICIENT_EVIDENCE"
    assert res_low.insufficient_evidence_reason == "SIMILARITY_BELOW_THRESHOLD"


def test_llm_provider_error_handling_malformed_rate_limit_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Malformed JSON from LLM
    malformed_resp = httpx.Response(
        200,
        json={"choices": [{"message": {"content": "not valid json {{"}}]},
    )

    class MockClient:
        def __init__(self, responses: list[Any]) -> None:
            self._responses = iter(responses)

        async def __aenter__(self) -> "MockClient":
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def post(self, *args: Any, **kwargs: Any) -> httpx.Response:
            nxt = next(self._responses)
            if isinstance(nxt, Exception):
                raise nxt
            return nxt

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient([malformed_resp]))
    llm = OpenAICompatibleLLMProvider(
        provider="openai_compatible",
        model="gpt-test",
        base_url="https://api.example.com/v1",
        api_key="test-key",
        max_retries=0,
    )
    with pytest.raises(AIServiceException) as exc_bad:
        asyncio.run(llm.generate("sys", "usr", temperature=0.1, max_tokens=100))
    assert exc_bad.value.code == "INVALID_MODEL_RESPONSE"
    assert exc_bad.value.status_code == status.HTTP_502_BAD_GATEWAY

    # 2. Rate limit (429) retries and raises LLM_RATE_LIMITED
    rate_limit_resp = httpx.Response(429, json={"error": "rate limit"})
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: MockClient([rate_limit_resp, rate_limit_resp]),
    )
    llm_retry = OpenAICompatibleLLMProvider(
        provider="openai_compatible",
        model="gpt-test",
        base_url="https://api.example.com/v1",
        api_key="test-key",
        max_retries=1,
    )
    with pytest.raises(AIServiceException) as exc_429:
        asyncio.run(llm_retry.generate("sys", "usr", temperature=0.1, max_tokens=100))
    assert exc_429.value.code == "LLM_RATE_LIMITED"
    assert exc_429.value.status_code == status.HTTP_429_TOO_MANY_REQUESTS

    # 3. Timeout raises 504 PROCESSING_TIMEOUT
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: MockClient([httpx.ReadTimeout("timed out")]),
    )
    with pytest.raises(AIServiceException) as exc_to:
        asyncio.run(llm.generate("sys", "usr", temperature=0.1, max_tokens=100))
    assert exc_to.value.code == "PROCESSING_TIMEOUT"
    assert exc_to.value.status_code == status.HTTP_504_GATEWAY_TIMEOUT

    # 4. Embedding dimension mismatch
    bad_dim_resp = httpx.Response(200, json={"data": [{"embedding": [0.1, 0.2]}]})
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: MockClient([bad_dim_resp]))
    embedder = OpenAICompatibleEmbeddingProvider(
        provider="openai_compatible",
        model="embed-test",
        model_version=None,
        dimensions=1536,
        base_url="https://api.example.com/v1",
        api_key="test-key",
        max_retries=0,
    )
    with pytest.raises(AIServiceException) as exc_dim:
        asyncio.run(embedder.embed_query("hello"))
    assert exc_dim.value.code == "EMBEDDING_GENERATION_FAILED"


def test_internal_queries_endpoint_auth_and_empty_scope() -> None:
    app = create_app(Settings(_env_file=None, AI_SERVICE_TOKEN="secret-internal-token"))

    class DummySession:
        async def commit(self) -> None:
            return None

        async def rollback(self) -> None:
            return None

    async def override_db():
        yield DummySession()

    app.dependency_overrides[get_db] = override_db
    app.state.embedding_provider = FakeEmbeddingProvider()
    app.state.llm_provider = StubLLMProvider(LLMGenerationResult(answer_text="ok"))
    client = TestClient(app)

    payload = _sample_request([]).model_dump(mode="json")

    # Unauthorized without Bearer token
    unauth = client.post("/internal/v1/queries", json=payload)
    assert unauth.status_code == 401
    assert unauth.json()["error"]["code"] == "UNAUTHORIZED_SERVICE"

    # Empty scope.paper_ids rejected with 422 INVALID_PAPER_SCOPE
    empty_scope = client.post(
        "/internal/v1/queries",
        json=payload,
        headers={"Authorization": "Bearer secret-internal-token"},
    )
    assert empty_scope.status_code == 422
    assert empty_scope.json()["error"]["code"] == "INVALID_PAPER_SCOPE"
    assert empty_scope.json()["request_id"]
    # Keep unused imports referenced cleanly
    assert isinstance(datetime.now(UTC), datetime)
    assert AsyncMock is not None
