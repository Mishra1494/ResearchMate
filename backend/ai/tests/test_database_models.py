import asyncio
import uuid
from decimal import Decimal

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from pgvector.sqlalchemy import Vector
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import AI_SCHEMA, Base, build_async_engine, build_session_factory, get_db
from app.core.exceptions import register_exception_handlers
from app.database.models import (
    AIDocument,
    AIProcessingJob,
    AIQueryRun,
    AnalysisResult,
    AnalysisRun,
    ChunkEmbedding,
    DocumentChunk,
    DocumentPage,
    DocumentProcessingRun,
    EmbeddingModel,
    GraphEdge,
    GraphEvidence,
    GraphNode,
    PaperExtraction,
    RetrievalResult,
)
from app.database.repositories import (
    AIJobRepository,
    ChunkRepository,
    DocumentRepository,
    EmbeddingRepository,
)

EXPECTED_AI_TABLES = {
    f"{AI_SCHEMA}.ai_documents",
    f"{AI_SCHEMA}.document_pages",
    f"{AI_SCHEMA}.document_processing_runs",
    f"{AI_SCHEMA}.document_chunks",
    f"{AI_SCHEMA}.embedding_models",
    f"{AI_SCHEMA}.chunk_embeddings",
    f"{AI_SCHEMA}.ai_processing_jobs",
    f"{AI_SCHEMA}.paper_extractions",
    f"{AI_SCHEMA}.ai_query_runs",
    f"{AI_SCHEMA}.retrieval_results",
    f"{AI_SCHEMA}.graph_nodes",
    f"{AI_SCHEMA}.graph_edges",
    f"{AI_SCHEMA}.graph_evidence",
    f"{AI_SCHEMA}.analysis_runs",
    f"{AI_SCHEMA}.analysis_results",
}


def test_all_15_ai_tables_registered_in_ai_schema() -> None:
    assert set(Base.metadata.tables.keys()) == EXPECTED_AI_TABLES
    for table in Base.metadata.tables.values():
        assert table.schema == AI_SCHEMA


def test_chunk_embeddings_uses_pgvector_type_and_hnsw_index() -> None:
    table = ChunkEmbedding.__table__
    embedding_col = table.c.embedding
    assert isinstance(embedding_col.type, Vector)
    assert embedding_col.type.dim == get_settings().embedding_dimensions

    index_names = {idx.name: idx for idx in table.indexes}
    assert "idx_chunk_embeddings_hnsw" in index_names
    hnsw_idx = index_names["idx_chunk_embeddings_hnsw"]
    assert hnsw_idx.dialect_options["postgresql"]["using"] == "hnsw"


def test_document_chunks_has_fts_gin_index() -> None:
    index_names = {idx.name: idx for idx in DocumentChunk.__table__.indexes}
    assert "idx_document_chunks_fts" in index_names
    assert index_names["idx_document_chunks_fts"].dialect_options["postgresql"]["using"] == "gin"


def test_get_db_returns_503_when_database_unconfigured() -> None:
    mini_app = FastAPI()
    register_exception_handlers(mini_app)
    mini_app.state.db_session_factory = None

    @mini_app.get("/db-check")
    async def _probe(session: AsyncSession = Depends(get_db)) -> dict[str, bool]:  # noqa: B008
        return {"ok": session is not None}

    response = TestClient(mini_app).get("/db-check")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DATABASE_UNAVAILABLE"


def test_embedding_dimension_settings_bounds() -> None:
    with pytest.raises(ValueError):
        Settings(_env_file=None, EMBEDDING_DIMENSIONS=2001)

    valid = Settings(_env_file=None, EMBEDDING_DIMENSIONS=768)
    assert valid.embedding_dimensions == 768


@pytest.mark.skipif(
    not get_settings().is_database_configured,
    reason="Supabase AI database credentials are not configured.",
)
def test_ai_schema_orm_repositories_pgvector_and_constraints_integration() -> None:
    async def _run() -> None:
        settings = get_settings()
        engine = build_async_engine(settings, use_migration_credentials=False)
        assert engine is not None
        session_factory = build_session_factory(engine)
        dim = settings.embedding_dimensions

        try:
            async with session_factory() as session:
                doc_repo = DocumentRepository(session)
                chunk_repo = ChunkRepository(session)
                emb_repo = EmbeddingRepository(session)
                job_repo = AIJobRepository(session)

                paper_id = uuid.uuid4()
                paper_file_id = uuid.uuid4()
                core_job_id = uuid.uuid4()
                workspace_id = uuid.uuid4()
                user_id = uuid.uuid4()

                doc = AIDocument(
                    paper_id=paper_id,
                    paper_file_id=paper_file_id,
                    original_filename="paper.pdf",
                    storage_bucket="researchmate-papers",
                    storage_key=f"papers/{paper_id}/v1.pdf",
                    checksum_sha256="a" * 64,
                    mime_type="application/pdf",
                    file_size_bytes=4096,
                    page_count=2,
                    document_status="PROCESSING",
                )
                await doc_repo.add(doc)

                page = DocumentPage(
                    document_id=doc.id,
                    page_number=1,
                    extracted_text="Retrieval-augmented generation improves scientific grounding.",
                    extraction_status="COMPLETED",
                    extraction_method="PYMUPDF",
                )
                job = AIProcessingJob(
                    core_job_id=core_job_id,
                    document_id=doc.id,
                    job_type="FULL_INGESTION",
                    status="PROCESSING",
                    progress=50,
                )
                session.add_all([page, job])
                await session.flush()

                run = DocumentProcessingRun(
                    document_id=doc.id,
                    ai_job_id=job.id,
                    run_number=1,
                    parser_name="pymupdf",
                    chunking_strategy="recursive",
                    chunk_size=512,
                    chunk_overlap=64,
                    status="COMPLETED",
                )
                session.add(run)
                await session.flush()

                doc.active_processing_run_id = run.id
                doc.document_status = "COMPLETED"

                chunk = DocumentChunk(
                    document_id=doc.id,
                    processing_run_id=run.id,
                    chunk_index=0,
                    content="Transformer models and hybrid pgvector retrieval support synthesis.",
                    token_count=9,
                    start_page=1,
                    end_page=1,
                    section_title="Introduction",
                    chunk_type="INTRODUCTION",
                )
                model = EmbeddingModel(
                    provider="test-provider",
                    model_name="test-embed",
                    model_version="v1",
                    dimensions=dim,
                    distance_metric="cosine",
                    is_active=True,
                )
                session.add_all([chunk, model])
                await session.flush()

                vec = [0.0] * dim
                vec[0] = 1.0
                emb = ChunkEmbedding(
                    chunk_id=chunk.id,
                    embedding_model_id=model.id,
                    embedding=vec,
                )
                extraction = PaperExtraction(
                    document_id=doc.id,
                    processing_run_id=run.id,
                    extraction_type="METHODOLOGY",
                    extracted_data={"summary": "Hybrid RAG", "pages": [1]},
                    status="COMPLETED",
                )
                qrun = AIQueryRun(
                    core_message_id=uuid.uuid4(),
                    workspace_id=workspace_id,
                    requested_by=user_id,
                    query_text="How does hybrid retrieval improve grounding?",
                    embedding_model_id=model.id,
                    status="COMPLETED",
                    execution_time_ms=42,
                )
                n1 = GraphNode(
                    node_type="METHOD",
                    canonical_name="Transformer",
                    normalized_key="transformer",
                )
                n2 = GraphNode(
                    node_type="CONCEPT",
                    canonical_name="RAG",
                    normalized_key="rag",
                )
                arun = AnalysisRun(
                    core_job_id=uuid.uuid4(),
                    workspace_id=workspace_id,
                    requested_by=user_id,
                    analysis_type="THEMATIC_ANALYSIS",
                    status="COMPLETED",
                )
                session.add_all([emb, extraction, qrun, n1, n2, arun])
                await session.flush()

                rres = RetrievalResult(
                    query_run_id=qrun.id,
                    chunk_id=chunk.id,
                    retrieval_method="HYBRID",
                    vector_score=Decimal("0.98760000"),
                    final_rank=1,
                    selected_for_context=True,
                )
                edge = GraphEdge(
                    source_node_id=n1.id,
                    target_node_id=n2.id,
                    relationship_type="USED_IN",
                )
                ares = AnalysisResult(
                    analysis_run_id=arun.id,
                    result_type="THEME",
                    result_data={"theme": "Hybrid Retrieval"},
                    confidence_score=Decimal("0.9100"),
                )
                session.add_all([rres, edge, ares])
                await session.flush()

                ev = GraphEvidence(
                    edge_id=edge.id,
                    document_id=doc.id,
                    chunk_id=chunk.id,
                    evidence_text="Transformer models support RAG synthesis.",
                    confidence_score=Decimal("0.8800"),
                )
                session.add(ev)
                await session.flush()

                assert (await doc_repo.get_by_paper_file_id(paper_file_id)) is not None
                assert len(await doc_repo.list_pages(doc.id)) == 1
                assert len(await chunk_repo.list_chunks_for_run(run.id)) == 1
                assert (
                    len(
                        await chunk_repo.list_chunks_by_ids(
                            [chunk.id], authorized_document_ids=[doc.id]
                        )
                    )
                    == 1
                )
                assert (
                    len(await chunk_repo.list_chunks_by_ids([chunk.id], authorized_document_ids=[]))
                    == 0
                )
                fetched_emb = await emb_repo.get_chunk_embedding(chunk.id, model.id)
                assert fetched_emb is not None and len(fetched_emb.embedding) == dim
                assert len(await job_repo.list_by_core_job_id(core_job_id)) == 1

                # pgvector cosine distance query
                qvec = [0.0] * dim
                qvec[0] = 0.8
                qvec[1] = 0.6
                dist_stmt = select(
                    ChunkEmbedding.embedding.cosine_distance(qvec).label("distance")
                ).where(ChunkEmbedding.embedding_model_id == model.id)
                distance = (await session.execute(dist_stmt)).scalar_one()
                assert distance == pytest.approx(0.2, abs=1e-4)

                # Reject self-loop edge
                with pytest.raises(IntegrityError):
                    async with session.begin_nested():
                        session.add(
                            GraphEdge(
                                source_node_id=n1.id,
                                target_node_id=n1.id,
                                relationship_type="SELF",
                            )
                        )
                        await session.flush()

                # Reject graph_evidence pointing to both node and edge
                with pytest.raises(IntegrityError):
                    async with session.begin_nested():
                        session.add(
                            GraphEvidence(
                                node_id=n1.id,
                                edge_id=edge.id,
                                document_id=doc.id,
                                chunk_id=chunk.id,
                                evidence_text="Dual target invalid",
                            )
                        )
                        await session.flush()

                await session.rollback()

            async with session_factory() as verify_session:
                count = (
                    await verify_session.execute(
                        text("SELECT COUNT(*) FROM ai_schema.ai_documents")
                    )
                ).scalar_one()
                assert count == 0
        finally:
            await engine.dispose()

    asyncio.run(_run())
