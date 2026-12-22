import asyncio
import uuid
from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, text

from app.core.config import Settings, get_settings
from app.core.database import build_async_engine, build_session_factory
from app.database.models import (
    AIDocument,
    AIQueryRun,
    ChunkEmbedding,
    DocumentChunk,
    DocumentProcessingRun,
    EmbeddingModel,
    RetrievalResult,
)
from app.database.repositories.query import QueryRepository
from app.main import create_app
from app.services.providers.base import EmbeddingProvider, LLMGenerationResult, LLMProvider
from app.services.providers.openai_compatible import LexicalFallbackReranker


class DeterministicIntegrationEmbedder(EmbeddingProvider):
    """Deterministic unit-norm embedder aligned with persisted test chunk vectors."""

    def __init__(self, dim: int) -> None:
        self._dim = dim

    @property
    def provider_name(self) -> str:
        return "integration-test-provider"

    @property
    def model_name(self) -> str:
        return "integration-test-embed"

    @property
    def dimensions(self) -> int:
        return self._dim

    async def embed_query(self, query_text: str) -> list[float]:
        vec = [0.0] * self._dim
        vec[0] = 0.8
        vec[1] = 0.6
        return vec


class DeterministicIntegrationLLM(LLMProvider):
    """Mock LLM reading the first context chunk_id to test end-to-end DB citation verification."""

    @property
    def provider_name(self) -> str:
        return "integration-mock-llm"

    @property
    def model_name(self) -> str:
        return "integration-mock-model"

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float,
        max_tokens: int,
    ) -> LLMGenerationResult:
        # Extract first <source ... chunk_id="..."> identifier emitted by ContextBuilder
        marker = 'chunk_id="'
        start = user_prompt.find(marker)
        if start == -1:
            return LLMGenerationResult(
                answer_text="No evidence available.",
                cited_chunks=[],
                insufficient_evidence=True,
                provider=self.provider_name,
                model=self.model_name,
            )
        start += len(marker)
        end = user_prompt.find('"', start)
        cited_id = user_prompt[start:end]
        return LLMGenerationResult(
            answer_text="FlashAttention reduces memory bandwidth bottlenecks [1].",
            cited_chunks=[{"chunk_id": cited_id, "evidence_text": "IO-aware attention tiling."}],
            insufficient_evidence=False,
            provider=self.provider_name,
            model=self.model_name,
            token_usage={"prompt_tokens": 80, "completion_tokens": 20, "total_tokens": 100},
        )


def _basis_vector(dim: int, primary_idx: int, secondary_idx: int | None = None) -> list[float]:
    vec = [0.0] * dim
    if secondary_idx is None:
        vec[primary_idx] = 1.0
    else:
        vec[primary_idx] = 0.8
        vec[secondary_idx] = 0.6
    return vec


@pytest.mark.skipif(
    not get_settings().is_database_configured,
    reason="Supabase AI database credentials are not configured.",
)
def test_live_supabase_rag_endpoint_persistence_and_scope_isolation() -> None:
    """Verify full POST /internal/v1/queries against live Supabase ai_schema, then clean up."""
    base_settings = get_settings()
    dim = base_settings.embedding_dimensions
    token = "integration-internal-token"

    test_settings = Settings(
        AI_SERVICE_TOKEN=token,
        RERANKER_PROVIDER="lexical_fallback",
    )

    auth_paper_id = uuid.uuid4()
    auth_file_id = uuid.uuid4()
    unauth_paper_id = uuid.uuid4()
    unauth_file_id = uuid.uuid4()
    pending_paper_id = uuid.uuid4()
    pending_file_id = uuid.uuid4()
    core_msg_id = uuid.uuid4()

    created_doc_ids: list[uuid.UUID] = []
    created_model_ids: list[uuid.UUID] = []
    created_query_run_ids: list[uuid.UUID] = []

    async def _seed_fixtures() -> tuple[uuid.UUID, uuid.UUID]:
        engine = build_async_engine(base_settings, use_migration_credentials=False)
        assert engine is not None
        session_factory = build_session_factory(engine)
        try:
            async with session_factory() as session:
                model = EmbeddingModel(
                    provider="integration-test-provider",
                    model_name="integration-test-embed",
                    model_version="v1",
                    dimensions=dim,
                    distance_metric="cosine",
                    is_active=True,
                )
                session.add(model)
                await session.flush()
                created_model_ids.append(model.id)

                doc_auth = AIDocument(
                    paper_id=auth_paper_id,
                    paper_file_id=auth_file_id,
                    original_filename="flash_attention.pdf",
                    storage_bucket="researchmate-papers",
                    storage_key=f"test/{auth_file_id}.pdf",
                    checksum_sha256="1" * 64,
                    mime_type="application/pdf",
                    file_size_bytes=2048,
                    page_count=10,
                    document_status="COMPLETED",
                    metadata_={"title": "FlashAttention: Fast and Memory-Efficient Attention"},
                )
                doc_unauth = AIDocument(
                    paper_id=unauth_paper_id,
                    paper_file_id=unauth_file_id,
                    original_filename="secret_other_workspace.pdf",
                    storage_bucket="researchmate-papers",
                    storage_key=f"test/{unauth_file_id}.pdf",
                    checksum_sha256="2" * 64,
                    mime_type="application/pdf",
                    file_size_bytes=2048,
                    page_count=8,
                    document_status="COMPLETED",
                    metadata_={"title": "Unauthorized Private Workspace Paper"},
                )
                doc_pending = AIDocument(
                    paper_id=pending_paper_id,
                    paper_file_id=pending_file_id,
                    original_filename="pending_upload.pdf",
                    storage_bucket="researchmate-papers",
                    storage_key=f"test/{pending_file_id}.pdf",
                    checksum_sha256="3" * 64,
                    mime_type="application/pdf",
                    file_size_bytes=1024,
                    document_status="PROCESSING",
                )
                session.add_all([doc_auth, doc_unauth, doc_pending])
                await session.flush()
                created_doc_ids.extend([doc_auth.id, doc_unauth.id, doc_pending.id])

                run_auth = DocumentProcessingRun(
                    document_id=doc_auth.id,
                    run_number=1,
                    status="COMPLETED",
                )
                run_unauth = DocumentProcessingRun(
                    document_id=doc_unauth.id,
                    run_number=1,
                    status="COMPLETED",
                )
                session.add_all([run_auth, run_unauth])
                await session.flush()

                doc_auth.active_processing_run_id = run_auth.id
                doc_unauth.active_processing_run_id = run_unauth.id

                chunk_auth = DocumentChunk(
                    document_id=doc_auth.id,
                    processing_run_id=run_auth.id,
                    chunk_index=0,
                    content=(
                        "FlashAttention uses IO-aware tiling to avoid materializing the large "
                        "attention matrix in GPU HBM, reducing memory bandwidth bottlenecks."
                    ),
                    token_count=22,
                    start_page=3,
                    end_page=4,
                    section_title="Method",
                    chunk_type="METHODOLOGY",
                )
                chunk_unauth = DocumentChunk(
                    document_id=doc_unauth.id,
                    processing_run_id=run_unauth.id,
                    chunk_index=0,
                    content=(
                        "FlashAttention memory bandwidth bottleneck confidential private workspace."
                    ),
                    token_count=12,
                    start_page=1,
                    end_page=1,
                    section_title="Abstract",
                    chunk_type="ABSTRACT",
                )
                session.add_all([chunk_auth, chunk_unauth])
                await session.flush()

                session.add_all(
                    [
                        ChunkEmbedding(
                            chunk_id=chunk_auth.id,
                            embedding_model_id=model.id,
                            embedding=_basis_vector(dim, 0, 1),  # Exact match to query [0.8, 0.6]
                        ),
                        ChunkEmbedding(
                            chunk_id=chunk_unauth.id,
                            embedding_model_id=model.id,
                            embedding=_basis_vector(dim, 0, 1),  # Same vector but unauthorized!
                        ),
                    ]
                )
                await session.commit()
                return chunk_auth.id, chunk_unauth.id
        finally:
            await engine.dispose()

    async def _verify_persisted_rows(query_run_ids: Sequence[uuid.UUID]) -> int:
        engine = build_async_engine(base_settings, use_migration_credentials=False)
        assert engine is not None
        session_factory = build_session_factory(engine)
        try:
            async with session_factory() as session:
                repo = QueryRepository(session)
                vec_hits = await repo.vector_search(
                    query_vector=_basis_vector(dim, 0, 1),
                    authorized_paper_ids=[auth_paper_id],
                    top_k=5,
                )
                assert len(vec_hits) == 1
                assert vec_hits[0].paper_id == auth_paper_id

                kw_hits = await repo.keyword_search(
                    query_text="FlashAttention memory bandwidth",
                    authorized_paper_ids=[auth_paper_id],
                    top_k=5,
                )
                assert len(kw_hits) == 1
                assert kw_hits[0].paper_id == auth_paper_id

                res_count = (
                    await session.execute(
                        text(
                            "SELECT COUNT(*) FROM ai_schema.retrieval_results "
                            "WHERE query_run_id = :qid"
                        ),
                        {"qid": query_run_ids[0]},
                    )
                ).scalar_one()
                return int(res_count)
        finally:
            await engine.dispose()

    async def _cleanup() -> None:
        engine = build_async_engine(base_settings, use_migration_credentials=False)
        if engine is None:
            return
        session_factory = build_session_factory(engine)
        try:
            async with session_factory() as session:
                if created_query_run_ids:
                    await session.execute(
                        delete(RetrievalResult).where(
                            RetrievalResult.query_run_id.in_(created_query_run_ids)
                        )
                    )
                    await session.execute(
                        delete(AIQueryRun).where(AIQueryRun.id.in_(created_query_run_ids))
                    )
                if created_doc_ids:
                    await session.execute(
                        delete(AIDocument).where(AIDocument.id.in_(created_doc_ids))
                    )
                if created_model_ids:
                    await session.execute(
                        delete(EmbeddingModel).where(EmbeddingModel.id.in_(created_model_ids))
                    )
                await session.commit()
        finally:
            await engine.dispose()

    try:
        auth_chunk_id, unauth_chunk_id = asyncio.run(_seed_fixtures())

        app = create_app(test_settings)
        app.state.embedding_provider = DeterministicIntegrationEmbedder(dim)
        app.state.reranker_provider = LexicalFallbackReranker()
        app.state.llm_provider = DeterministicIntegrationLLM()

        with TestClient(app) as client:
            # 1. Authorized COMPLETED RAG query
            resp = client.post(
                "/internal/v1/queries",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "request_id": str(uuid.uuid4()),
                    "user_id": str(uuid.uuid4()),
                    "workspace_id": str(uuid.uuid4()),
                    "conversation_id": str(uuid.uuid4()),
                    "core_message_id": str(core_msg_id),
                    "query": {
                        "text": "How does FlashAttention reduce memory bandwidth bottlenecks?",
                        "language": "en",
                    },
                    "scope": {"type": "WORKSPACE", "paper_ids": [str(auth_paper_id)]},
                    "retrieval_options": {"use_hybrid_search": True, "use_reranking": True},
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["success"] is True
            data = body["data"]
            created_query_run_ids.append(uuid.UUID(data["query_id"]))
            assert data["status"] == "COMPLETED"
            assert data["retrieval_metadata"]["retrieval_method"] == "HYBRID"
            assert len(data["citations"]) == 1
            citation = data["citations"][0]
            assert citation["source_chunk_id"] == str(auth_chunk_id)
            assert citation["source_chunk_id"] != str(unauth_chunk_id)
            assert citation["paper_id"] == str(auth_paper_id)
            assert citation["paper_file_id"] == str(auth_file_id)
            assert citation["paper_title"] == "FlashAttention: Fast and Memory-Efficient Attention"
            assert citation["page_number"] == 3
            assert citation["section"] == "Method"

            # 2. Un-ingested paper scope -> HTTP 200 INSUFFICIENT_EVIDENCE
            pending_resp = client.post(
                "/internal/v1/queries",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "request_id": str(uuid.uuid4()),
                    "user_id": str(uuid.uuid4()),
                    "workspace_id": str(uuid.uuid4()),
                    "conversation_id": str(uuid.uuid4()),
                    "core_message_id": str(uuid.uuid4()),
                    "query": {"text": "What does pending upload say?", "language": "en"},
                    "scope": {"type": "SELECTED_PAPERS", "paper_ids": [str(pending_paper_id)]},
                },
            )
            assert pending_resp.status_code == 200
            pending_data = pending_resp.json()["data"]
            created_query_run_ids.append(uuid.UUID(pending_data["query_id"]))
            assert pending_data["status"] == "INSUFFICIENT_EVIDENCE"
            assert pending_data["insufficient_evidence_reason"] == "DOCUMENTS_NOT_INGESTED"

        persisted_result_count = asyncio.run(_verify_persisted_rows(created_query_run_ids))
        assert persisted_result_count == 1
    finally:
        asyncio.run(_cleanup())
