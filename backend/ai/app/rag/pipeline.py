import logging
import time
import uuid
from datetime import UTC, datetime

from fastapi import status

from app.core.config import Settings
from app.core.exceptions import AIServiceException
from app.database.repositories.query import QueryRepository
from app.rag.citation_validator import validate_and_build_citations
from app.rag.context_builder import build_context_passages
from app.rag.prompts import RAG_PROMPT_VERSION, RAG_SYSTEM_PROMPT, build_rag_user_prompt
from app.rag.query_processor import QueryRewriter, process_query
from app.rag.retriever import HybridRetriever
from app.rag.types import RetrievedChunk
from app.schemas.rag import (
    AnswerPayload,
    ModelMetadata,
    RAGQueryData,
    RAGQueryRequest,
    RetrievalMetadata,
)
from app.services.providers.base import EmbeddingProvider, LLMProvider, RerankerProvider
from app.services.providers.openai_compatible import LexicalFallbackReranker

logger = logging.getLogger(__name__)

_DEFAULT_INSUFFICIENT_MESSAGE = (
    "Insufficient supporting evidence was found in the authorized papers to answer "
    "this question reliably."
)


class RAGPipeline:
    """Orchestrates the end-to-end grounded RAG query pipeline with DB telemetry."""

    def __init__(
        self,
        *,
        settings: Settings,
        query_repository: QueryRepository,
        embedding_provider: EmbeddingProvider,
        reranker_provider: RerankerProvider,
        llm_provider: LLMProvider,
        query_rewriter: QueryRewriter | None = None,
    ) -> None:
        self._settings = settings
        self._repo = query_repository
        self._retriever = HybridRetriever(
            query_repository=query_repository,
            embedding_provider=embedding_provider,
        )
        self._reranker = reranker_provider
        self._fallback_reranker = LexicalFallbackReranker()
        self._llm = llm_provider
        self._rewriter = query_rewriter

    async def execute(self, request: RAGQueryRequest) -> RAGQueryData:
        """Execute all RAG stages and persist query/retrieval records to ai_schema."""
        if not request.scope.paper_ids:
            raise AIServiceException(
                code="INVALID_PAPER_SCOPE",
                message="Authorized scope.paper_ids must not be empty.",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                retryable=False,
            )

        started = time.perf_counter()
        query_run_id = uuid.uuid4()
        now_utc = datetime.now(UTC)

        vector_top_k = request.retrieval_options.vector_top_k or self._settings.rag_vector_top_k
        keyword_top_k = request.retrieval_options.keyword_top_k or self._settings.rag_keyword_top_k
        rrf_k = request.retrieval_options.rrf_k or self._settings.rag_rrf_k
        candidate_limit = self._settings.rag_candidate_limit
        rerank_top_n = request.retrieval_options.top_k or self._settings.rag_rerank_top_n
        min_similarity = (
            request.retrieval_options.min_similarity
            if request.retrieval_options.min_similarity is not None
            else self._settings.rag_min_vector_similarity
        )
        temperature = (
            request.generation_options.temperature
            if request.generation_options.temperature is not None
            else self._settings.rag_default_temperature
        )
        max_tokens = (
            request.generation_options.max_tokens
            if request.generation_options.max_tokens is not None
            else self._settings.rag_default_max_tokens
        )
        use_rewriting = (
            request.retrieval_options.use_query_rewriting
            if request.retrieval_options.use_query_rewriting is not None
            else self._settings.rag_enable_query_rewriting
        )

        retrieval_config = {
            "scope_type": request.scope.type,
            "paper_count": len(request.scope.paper_ids),
            "vector_top_k": vector_top_k,
            "keyword_top_k": keyword_top_k,
            "rrf_k": rrf_k,
            "use_hybrid_search": request.retrieval_options.use_hybrid_search,
            "use_reranking": request.retrieval_options.use_reranking,
            "min_similarity": min_similarity,
        }
        generation_config = {
            "temperature": temperature,
            "max_tokens": max_tokens,
            "prompt_version": RAG_PROMPT_VERSION,
            "context_token_budget": self._settings.rag_context_token_budget,
        }

        processed = await process_query(
            request.query.text,
            language=request.query.language,
            rewriter=self._rewriter,
            enable_rewriting=use_rewriting,
        )

        ready_count = await self._repo.count_ready_documents(
            authorized_paper_ids=request.scope.paper_ids,
            paper_file_ids=request.scope.paper_file_ids,
        )
        if ready_count == 0:
            return await self._finish_insufficient_evidence(
                query_run_id=query_run_id,
                request=request,
                rewritten_query=processed.rewritten_text,
                embedding_model_id=None,
                retrieval_config=retrieval_config,
                generation_config=generation_config,
                retrieval_method="NONE",
                ranked_chunks=[],
                selected_chunk_ids=set(),
                reason="DOCUMENTS_NOT_INGESTED",
                answer_text=(
                    "None of the authorized papers have completed PDF ingestion yet. "
                    "Please wait until document processing completes."
                ),
                started=started,
                created_at=now_utc,
            )

        retrieval_out = await self._retriever.retrieve(
            query_text=processed.search_text,
            authorized_paper_ids=request.scope.paper_ids,
            paper_file_ids=request.scope.paper_file_ids,
            section_title=request.scope.section_title,
            vector_top_k=vector_top_k,
            keyword_top_k=keyword_top_k,
            rrf_k=rrf_k,
            candidate_limit=candidate_limit,
            use_hybrid_search=request.retrieval_options.use_hybrid_search,
        )

        candidates = retrieval_out.candidates
        if not candidates:
            return await self._finish_insufficient_evidence(
                query_run_id=query_run_id,
                request=request,
                rewritten_query=processed.rewritten_text,
                embedding_model_id=retrieval_out.embedding_model_id,
                retrieval_config=retrieval_config,
                generation_config=generation_config,
                retrieval_method=retrieval_out.retrieval_method,
                ranked_chunks=[],
                selected_chunk_ids=set(),
                reason="NO_RELEVANT_CHUNKS",
                answer_text=_DEFAULT_INSUFFICIENT_MESSAGE,
                started=started,
                created_at=now_utc,
            )

        # Gate noisy retrieval when neither semantic similarity meets threshold nor keywords match
        max_vec = max((c.vector_score or 0.0) for c in candidates)
        has_keyword_match = any((c.keyword_score or 0.0) > 0.0 for c in candidates)
        if max_vec < min_similarity and not has_keyword_match:
            return await self._finish_insufficient_evidence(
                query_run_id=query_run_id,
                request=request,
                rewritten_query=processed.rewritten_text,
                embedding_model_id=retrieval_out.embedding_model_id,
                retrieval_config=retrieval_config,
                generation_config=generation_config,
                retrieval_method=retrieval_out.retrieval_method,
                ranked_chunks=candidates,
                selected_chunk_ids=set(),
                reason="SIMILARITY_BELOW_THRESHOLD",
                answer_text=_DEFAULT_INSUFFICIENT_MESSAGE,
                started=started,
                created_at=now_utc,
            )

        reranked_chunks, reranking_applied, fallback_used = await self._apply_reranking(
            processed.normalized_text,
            candidates,
            use_reranking=request.retrieval_options.use_reranking,
            top_n=rerank_top_n,
        )

        passages = build_context_passages(
            reranked_chunks,
            token_budget=self._settings.rag_context_token_budget,
        )
        if not passages:
            return await self._finish_insufficient_evidence(
                query_run_id=query_run_id,
                request=request,
                rewritten_query=processed.rewritten_text,
                embedding_model_id=retrieval_out.embedding_model_id,
                retrieval_config=retrieval_config,
                generation_config=generation_config,
                retrieval_method=retrieval_out.retrieval_method,
                ranked_chunks=reranked_chunks,
                selected_chunk_ids=set(),
                reason="CONTEXT_BUDGET_EMPTY",
                answer_text=_DEFAULT_INSUFFICIENT_MESSAGE,
                started=started,
                created_at=now_utc,
            )

        selected_ids = {p.chunk.chunk_id for p in passages}
        user_prompt = build_rag_user_prompt(processed.normalized_text, passages)

        try:
            llm_result = await self._llm.generate(
                RAG_SYSTEM_PROMPT,
                user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception:
            await self._persist_failed_run(
                query_run_id=query_run_id,
                request=request,
                rewritten_query=processed.rewritten_text,
                embedding_model_id=retrieval_out.embedding_model_id,
                retrieval_config=retrieval_config,
                generation_config=generation_config,
                ranked_chunks=reranked_chunks,
                selected_chunk_ids=selected_ids,
                started=started,
            )
            raise

        citation_check = validate_and_build_citations(llm_result.cited_chunks, passages)
        if llm_result.insufficient_evidence or citation_check.all_citations_rejected:
            reason = (
                "INVALID_CITATIONS_REJECTED"
                if citation_check.all_citations_rejected and not llm_result.insufficient_evidence
                else "MODEL_REPORTED_INSUFFICIENT_EVIDENCE"
            )
            answer_text = (
                _DEFAULT_INSUFFICIENT_MESSAGE
                if citation_check.all_citations_rejected and not llm_result.insufficient_evidence
                else (llm_result.answer_text or _DEFAULT_INSUFFICIENT_MESSAGE)
            )
            return await self._finish_insufficient_evidence(
                query_run_id=query_run_id,
                request=request,
                rewritten_query=processed.rewritten_text,
                embedding_model_id=retrieval_out.embedding_model_id,
                retrieval_config=retrieval_config,
                generation_config=generation_config,
                retrieval_method=retrieval_out.retrieval_method,
                ranked_chunks=reranked_chunks,
                selected_chunk_ids=selected_ids,
                reason=reason,
                answer_text=answer_text,
                started=started,
                created_at=now_utc,
                llm_provider=llm_result.provider,
                llm_model=llm_result.model,
                token_usage=llm_result.token_usage,
                reranking_applied=reranking_applied,
                fallback_used=fallback_used,
            )

        elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
        completed_at = datetime.now(UTC)

        await self._repo.persist_query_execution(
            query_run_id=query_run_id,
            core_message_id=request.core_message_id,
            workspace_id=request.workspace_id,
            requested_by=request.user_id,
            query_text=processed.normalized_text,
            rewritten_query=processed.rewritten_text,
            embedding_model_id=retrieval_out.embedding_model_id,
            llm_provider=llm_result.provider,
            llm_model=llm_result.model,
            retrieval_config=retrieval_config,
            generation_config=generation_config,
            status="COMPLETED",
            execution_time_ms=elapsed_ms,
            completed_at=completed_at,
            ranked_chunks=reranked_chunks,
            selected_chunk_ids=selected_ids,
        )

        return RAGQueryData(
            query_id=query_run_id,
            status="COMPLETED",
            answer=AnswerPayload(text=llm_result.answer_text, evidence_grounded=True),
            citations=citation_check.citations,
            retrieval_metadata=RetrievalMetadata(
                retrieval_method=retrieval_out.retrieval_method,
                retrieved_chunks=len(candidates),
                reranked_chunks=len(reranked_chunks),
                context_chunks=len(passages),
                reranking_applied=reranking_applied,
                reranker_fallback_used=fallback_used,
                rewritten_query=processed.rewritten_text,
                execution_time_ms=elapsed_ms,
            ),
            model_metadata=ModelMetadata(
                provider=llm_result.provider,
                model=llm_result.model,
                prompt_version=RAG_PROMPT_VERSION,
                token_usage=llm_result.token_usage,
            ),
            created_at=completed_at,
        )

    async def _apply_reranking(
        self,
        query_text: str,
        candidates: list[RetrievedChunk],
        *,
        use_reranking: bool,
        top_n: int,
    ) -> tuple[list[RetrievedChunk], bool, bool]:
        if not use_reranking or not candidates:
            return candidates[:top_n], False, False

        by_id = {c.chunk_id: c for c in candidates}
        fallback_used = self._reranker.is_fallback
        try:
            results = await self._reranker.rerank(query_text, candidates, top_n=top_n)
        except Exception as exc:
            if not self._settings.reranker_fallback_on_error:
                raise
            logger.warning(
                "Primary reranker (%s) failed (%s); falling back to lexical reranker.",
                self._reranker.provider_name,
                type(exc).__name__,
            )
            results = await self._fallback_reranker.rerank(query_text, candidates, top_n=top_n)
            fallback_used = True

        ordered: list[RetrievedChunk] = []
        seen_ids: set[uuid.UUID] = set()
        for item in results:
            chunk = by_id.get(item.chunk_id)
            if chunk is not None and item.chunk_id not in seen_ids:
                chunk.rerank_score = round(item.score, 8)
                ordered.append(chunk)
                seen_ids.add(item.chunk_id)

        return ordered, True, fallback_used

    async def _finish_insufficient_evidence(
        self,
        *,
        query_run_id: uuid.UUID,
        request: RAGQueryRequest,
        rewritten_query: str | None,
        embedding_model_id: uuid.UUID | None,
        retrieval_config: dict[str, object],
        generation_config: dict[str, object],
        retrieval_method: str,
        ranked_chunks: list[RetrievedChunk],
        selected_chunk_ids: set[uuid.UUID],
        reason: str,
        answer_text: str,
        started: float,
        created_at: datetime,
        llm_provider: str | None = None,
        llm_model: str | None = None,
        token_usage: dict[str, int] | None = None,
        reranking_applied: bool = False,
        fallback_used: bool = False,
    ) -> RAGQueryData:
        elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
        completed_at = datetime.now(UTC)

        await self._repo.persist_query_execution(
            query_run_id=query_run_id,
            core_message_id=request.core_message_id,
            workspace_id=request.workspace_id,
            requested_by=request.user_id,
            query_text=request.query.text.strip(),
            rewritten_query=rewritten_query,
            embedding_model_id=embedding_model_id,
            llm_provider=llm_provider or self._llm.provider_name,
            llm_model=llm_model or self._llm.model_name,
            retrieval_config={**retrieval_config, "insufficient_evidence_reason": reason},
            generation_config=generation_config,
            status="COMPLETED",
            execution_time_ms=elapsed_ms,
            completed_at=completed_at,
            ranked_chunks=ranked_chunks,
            selected_chunk_ids=selected_chunk_ids,
        )

        return RAGQueryData(
            query_id=query_run_id,
            status="INSUFFICIENT_EVIDENCE",
            insufficient_evidence_reason=reason,
            answer=AnswerPayload(text=answer_text, evidence_grounded=False),
            citations=[],
            retrieval_metadata=RetrievalMetadata(
                retrieval_method=retrieval_method,  # type: ignore[arg-type]
                retrieved_chunks=len(ranked_chunks),
                reranked_chunks=len(ranked_chunks) if reranking_applied else 0,
                context_chunks=len(selected_chunk_ids),
                reranking_applied=reranking_applied,
                reranker_fallback_used=fallback_used,
                rewritten_query=rewritten_query,
                execution_time_ms=elapsed_ms,
            ),
            model_metadata=ModelMetadata(
                provider=llm_provider,
                model=llm_model,
                prompt_version=RAG_PROMPT_VERSION,
                token_usage=token_usage,
            ),
            created_at=completed_at or created_at,
        )

    async def _persist_failed_run(
        self,
        *,
        query_run_id: uuid.UUID,
        request: RAGQueryRequest,
        rewritten_query: str | None,
        embedding_model_id: uuid.UUID | None,
        retrieval_config: dict[str, object],
        generation_config: dict[str, object],
        ranked_chunks: list[RetrievedChunk],
        selected_chunk_ids: set[uuid.UUID],
        started: float,
    ) -> None:
        elapsed_ms = max(0, int((time.perf_counter() - started) * 1000))
        try:
            await self._repo.persist_query_execution(
                query_run_id=query_run_id,
                core_message_id=request.core_message_id,
                workspace_id=request.workspace_id,
                requested_by=request.user_id,
                query_text=request.query.text.strip(),
                rewritten_query=rewritten_query,
                embedding_model_id=embedding_model_id,
                llm_provider=self._llm.provider_name,
                llm_model=self._llm.model_name,
                retrieval_config=retrieval_config,
                generation_config=generation_config,
                status="FAILED",
                execution_time_ms=elapsed_ms,
                completed_at=datetime.now(UTC),
                ranked_chunks=ranked_chunks,
                selected_chunk_ids=selected_chunk_ids,
            )
        except Exception as persist_exc:
            logger.warning(
                "Failed to persist FAILED ai_query_runs record: %s",
                type(persist_exc).__name__,
            )
