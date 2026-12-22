# 10 – RAG Query Pipeline Implementation

**Status:** Implemented & verified (mocked external LLM/embedding/reranker providers + live Supabase `ai_schema` retrieval/persistence; live external AI provider endpoints deferred until Prompt 09 & provider API keys are configured)  
**Date:** 2026-12-22  
**Primary Service:** Python AI Backend (`backend/ai/`)  
**Orchestration Client:** Java Core Backend (`backend/core/`, `AiQueryClient`)  
**Endpoint:** `POST /internal/v1/queries`

---

## 1. Repository Gaps Observed During Inspection

1. **Prompt 09 (`09-pdf-ingestion-pipeline.md`) Not Yet Implemented:** There is no PDF ingestion, chunking worker, or pre-existing embedding module in `backend/ai/`. Prompt 10 introduces a provider-independent `EmbeddingProvider` interface aligned with `Settings.embedding_dimensions` (`1536`) so Prompt 09 can reuse it directly.
2. **Core Application Endpoints Not Yet Implemented:** `backend/core/` contains the health endpoint, JPA entities, and repositories (Prompts 01–07) without user/workspace/conversation controllers yet. A scoped internal `AiQueryClient` (`RestClient`) is added under `com.researchmate.ai` without adding out-of-scope auth or conversation UIs.
3. **Contract Discrepancies Reconciled:**
   - Local development runs Python AI on `127.0.0.1:8001` (`AI_SERVICE_URL`), rather than `ai:8000` in Docker examples.
   - Because `ai_schema` does not mirror `core_schema.papers.title`, Python resolves `citations[].paper_title` from `ai_documents.metadata["title"]` with fallback to `ai_documents.original_filename`.
   - `INSUFFICIENT_EVIDENCE` is returned as HTTP `200 OK` (`success: true`, `data.status: "INSUFFICIENT_EVIDENCE"`), never as a 5xx error.
4. **Missing External API Credentials in Root `.env`:** `AI_SERVICE_TOKEN`, embedding keys, LLM keys, and cross-encoder keys are absent from `.env`. Safe placeholders were added to `.env.example` and `backend/ai/.env.example`.

---

## 2. RAG Query Pipeline Architecture

`POST /internal/v1/queries` (guarded by `require_internal_service_auth` checking constant-time `Authorization: Bearer <AI_SERVICE_TOKEN>`) executes:

1. **Scope Validation:** Rejects empty `scope.paper_ids` with HTTP `422 INVALID_PAPER_SCOPE` (never falls back to an unscoped search).
2. **Ingestion Readiness Gate:** Checks `ai_schema.ai_documents` for `document_status = 'COMPLETED'` and `active_processing_run_id IS NOT NULL` within `scope.paper_ids`. If `0` ready documents exist, returns HTTP `200` `INSUFFICIENT_EVIDENCE` (`DOCUMENTS_NOT_INGESTED`).
3. **Query Processing (`app/rag/query_processor.py`):** NFKC normalization, control-character stripping, whitespace collapsing, and optional `QueryRewriter` hook (`rag_enable_query_rewriting`).
4. **Dense Vector Search (`app/database/repositories/query.py`):** Embeds query via `EmbeddingProvider`, validates exact vector dimension (`1536`), resolves active compatible `embedding_models` row, and queries `chunk_embeddings` using pgvector cosine distance (`<=>` with `extensions.vector_cosine_ops` HNSW index) restricted strictly to `authorized_paper_ids`, `active_processing_run_id`, and optional `paper_file_ids` / `section_title`.
5. **Full-Text Search (`app/database/repositories/query.py`):** Queries `document_chunks` using PostgreSQL `to_tsvector('english', content) @@ websearch_to_tsquery('english', ...)` and `ts_rank_cd`, matching `idx_document_chunks_fts` (GIN) under identical authorization and metadata filters.
6. **Reciprocal Rank Fusion (`app/rag/fusion.py`):** Combines vector & keyword ordinal ranks using `score = sum(1 / (rrf_k + rank))` (default `k = 60`), preserving per-method scores and deterministic tie-breaking.
7. **Similarity Gate & Reranking (`app/services/providers/openai_compatible.py`):**
   - If neither max vector similarity exceeds `rag_min_vector_similarity` (`0.15`) nor any keyword match exists, returns HTTP `200` `INSUFFICIENT_EVIDENCE` (`SIMILARITY_BELOW_THRESHOLD`).
   - Primary cross-encoder reranking via `HttpRerankerProvider` (`/rerank`) with configurable graceful fallback to `LexicalFallbackReranker` (`reranker_fallback_on_error = True`). **Note:** `LexicalFallbackReranker` is explicitly flagged (`reranker_fallback_used: true`) as a deterministic heuristic fallback, not a cross-encoder equivalent.
8. **Context Window Construction (`app/rag/context_builder.py`):** Deduplicates by `chunk_id` and normalized text, preserves full source attribution, respects `rag_context_token_budget` (`4000`) without truncating selected chunks mid-passage, and wraps retrieved text in `<source ...>` delimiters to mitigate prompt injection.
9. **Grounded LLM Generation (`app/rag/prompts.py`, `OpenAICompatibleLLMProvider`):** Uses versioned prompt `rag-v1.0` enforcing retrieved-evidence grounding, strict JSON output, explicit insufficient-evidence reporting, distinction of evidence vs. inference, contradiction highlighting, and bounded retries/timeouts (`execute_with_retry`).
10. **Citation Validation (`app/rag/citation_validator.py`):** Verifies every LLM-cited `chunk_id` against the exact `<source>` context chunks, validates `page_number` bounds (`[start_page, end_page]`), hydrates authoritative `paper_id`, `paper_file_id`, `paper_title`, and `section` from DB metadata, and downgrades to HTTP `200` `INSUFFICIENT_EVIDENCE` (`INVALID_CITATIONS_REJECTED`) if all cited sources were fabricated/invalid.
11. **Database Persistence (`ai_query_runs` & `retrieval_results`):** Persists run telemetry, scores (`vector_score`, `keyword_score`, `fusion_score`, `rerank_score`), `final_rank`, `selected_for_context`, model metadata, and duration inside `ai_schema`.

---

## 3. Verification Summary

- **Python Linting (`ruff check .`):** `All checks passed!` (`0` errors).
- **Python Test Suite (`pytest -v`):** `23 passed` (`test_database_models.py`, `test_health.py`, `test_rag_pipeline.py`, `test_rag_supabase_integration.py`).
  - Unit tests verified query normalization/rewriting, RRF, deduplication & token budgets, citation rejection/hydration, `INSUFFICIENT_EVIDENCE`, timeouts, `429` retry exhaustion, malformed JSON handling, and empty-scope/auth enforcement using mocked HTTP/provider stubs.
  - Supabase integration test verified real `pgvector` cosine search, PostgreSQL FTS GIN search, unauthorized paper exclusion, un-ingested paper `INSUFFICIENT_EVIDENCE`, citation hydration, and `ai_query_runs` + `retrieval_results` persistence with deterministic mock providers against temporary `ai_schema` rows (cleaned up completely afterward).
- **Java Core Client (`AiQueryClient`):** Verified via `AiQueryClientTest` (`MockRestServiceServer`) for bearer auth headers, snake_case contract serialization, `COMPLETED` citation parsing, `INSUFFICIENT_EVIDENCE` HTTP `200`, and `UNAUTHORIZED_SERVICE` `401` error mapping.
- **Not Yet Verified:** Live end-to-end HTTP calls against external OpenAI-compatible LLM/embedding endpoints or external HTTP rerankers (requires configuring provider API keys in `.env`), and end-to-end user chat flow through Core conversation controllers (deferred to workspace/chat API implementation tasks).
