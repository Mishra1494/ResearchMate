# 08 – AI Database Implementation (Python + SQLAlchemy + Alembic + pgvector)

**Status:** Completed and verified  
**Date:** 2026-12-22  
**Owner:** Python AI Backend (`backend/ai/`)  
**Database & Schema:** Supabase PostgreSQL 17.12 (`ai_schema`), pgvector `0.8.2` (`extensions` schema)  
**Migration Tool:** Alembic (`1.20.1`, asyncpg)  
**ORM:** SQLAlchemy `2.1.10` (`pgvector==0.5.1`)

---

## 1. Overview & Implemented Tables (15 Application Tables)

Phase 08 implements the complete **15-table AI Database Layer** inside `ai_schema` via versioned Alembic revisions `002` through `008` (building atop Prompt 06's `001_initial_ai_schema`), paired with modular SQLAlchemy 2.x models and async repository classes integrated with FastAPI's async engine and session lifecycle.

All 15 application tables + `alembic_version` (`16` total tables in `ai_schema`) are owned by `researchmate_ai_migrator`. Zero tables were created in `public`, and `core_schema` (`28` tables) was untouched.

### Module & Migration Inventory

| Revision | Down Revision | Description | Tables Created |
|---|---|---|---|
| `001_initial_ai_schema` | *(base)* | Schema comment metadata (`ai_schema`) | *(none)* |
| `002_create_document_tables` | `001_initial_ai_schema` | `ai_schema.set_updated_at()` + Document management | `ai_documents`, `document_pages` |
| `003_create_chunk_tables` | `002_create_document_tables` | Processing runs + chunks + FTS GIN index | `document_processing_runs`, `document_chunks` |
| `004_create_embedding_tables` | `003_create_chunk_tables` | Embedding models + `pgvector` HNSW table | `embedding_models`, `chunk_embeddings` |
| `005_create_job_tables` | `004_create_embedding_tables` | AI job tracking + structured paper extractions | `ai_processing_jobs`, `paper_extractions` |
| `006_create_retrieval_tables` | `005_create_job_tables` | Query execution & hybrid retrieval trace | `ai_query_runs`, `retrieval_results` |
| `007_create_graph_tables` | `006_create_retrieval_tables` | Knowledge graph nodes, edges & evidence | `graph_nodes`, `graph_edges`, `graph_evidence` |
| `008_create_analysis_tables` | `007_create_graph_tables` | Cross-paper synthesis & research gap results | `analysis_runs`, `analysis_results` |

---

## 2. Purpose of Each Table & Cross-Service Boundaries

### Document Management (`002`)
- **`ai_documents`**: AI-side registration per uploaded PDF version (`paper_id`, unique `paper_file_id`, storage bucket/key, `checksum_sha256` `CHAR(64)`, `file_size_bytes > 0`, `page_count`, `language`, `document_status`, nullable `active_processing_run_id`, `metadata` `JSONB`). `paper_id` and `paper_file_id` are external Core UUIDs with no cross-schema foreign keys.
- **`document_pages`**: Page-level extracted text (`extracted_text`), `extraction_status` (`PENDING|COMPLETED|FAILED|SKIPPED`), and `extraction_method` (`PYMUPDF|PDFPLUMBER|OCR`), enforcing `UNIQUE (document_id, page_number)`.

### Processing Runs & Chunks (`003`)
- **`document_processing_runs`**: Reprocessing history (`run_number > 0`, `parser_name`, `parser_version`, `chunking_strategy`, `chunk_size > 0`, `chunk_overlap >= 0`, `status`, nullable `ai_job_id` FK added in `005`, `processing_config` `JSONB`), enforcing `UNIQUE (document_id, run_number)`. Also adds `fk_ai_documents_active_processing_run` (`ON DELETE SET NULL`).
- **`document_chunks`**: Non-empty text chunks tied to both `document_id` and `processing_run_id` (`ON DELETE CASCADE`), preserving `chunk_index >= 0`, `start_page`/`end_page`, `section_title`, `chunk_type`, and `UNIQUE (processing_run_id, chunk_index)`. Indexed with `idx_document_chunks_fts` (`USING GIN (to_tsvector('english', content))`) for keyword retrieval.

### Embeddings & Vector Search (`004`)
- **`embedding_models`**: Tracks provider, `model_name`, optional `model_version` (unique expression index on `(provider, model_name, COALESCE(model_version, ''))`), `dimensions > 0`, `distance_metric` (`cosine|l2|inner_product`), `is_active`, and `configuration` (`JSONB`).
- **`chunk_embeddings`**: Stores typed `VECTOR(n)` embeddings (`n = settings.embedding_dimensions`, default `1536`) linked to `document_chunks(id)` (`ON DELETE CASCADE`) and `embedding_models(id)` (`ON DELETE RESTRICT`), with `UNIQUE (chunk_id, embedding_model_id)`.

### AI Processing Jobs & Paper Extractions (`005`)
- **`ai_processing_jobs`**: Python worker execution tracking (`core_job_id` external Core UUID without cross-schema FK, nullable `document_id`, `job_type`, `status`, `retry_count`, `max_retries`, `progress BETWEEN 0 AND 100`, `worker_id`, error details, `input_metadata`/`output_metadata`).
- **`paper_extractions`**: Evidence-grounded structured paper extractions (`RESEARCH_OBJECTIVE`, `METHODOLOGY`, `DATASET`, `EXPERIMENTAL_SETUP`, `RESULTS`, `CONTRIBUTIONS`, `LIMITATIONS`, `FUTURE_WORK`) tied to `document_id` and `processing_run_id`.

### RAG Query & Retrieval Trace (`006`)
- **`ai_query_runs`**: Logs RAG execution parameters tied to external Core UUIDs (`core_message_id`, `workspace_id`, `requested_by`) and optional `embedding_model_id` (`ON DELETE SET NULL`).
- **`retrieval_results`**: Stores per-chunk `VECTOR`/`KEYWORD`/`HYBRID` scores (`vector_score`, `keyword_score`, `fusion_score`, `rerank_score`), `final_rank > 0`, `selected_for_context`, and `UNIQUE (query_run_id, chunk_id)`.

### Knowledge Graph (`007`)
- **`graph_nodes`**: Shared normalized entity nodes (`CONCEPT|METHOD|MODEL|DATASET|METRIC|AUTHOR|INSTITUTION|RESEARCH_PROBLEM`) uniquely keyed by `(node_type, normalized_key)`, with `trg_graph_nodes_updated_at`.
- **`graph_edges`**: Directed relationships between `source_node_id` and `target_node_id`, forbidding self-loops (`source_node_id <> target_node_id`) and duplicate `(source_node_id, target_node_id, relationship_type)`.
- **`graph_evidence`**: Traceable chunk evidence supporting graph entities, enforcing XOR target integrity (`(node_id IS NOT NULL AND edge_id IS NULL) OR (node_id IS NULL AND edge_id IS NOT NULL)`) and `confidence_score BETWEEN 0 AND 1`.

### Research Analysis (`008`)
- **`analysis_runs`**: Cross-paper analysis runs tied to external Core UUIDs (`core_job_id`, `workspace_id`, `requested_by`).
- **`analysis_results`**: Structured outputs (`COMPARISON|THEME|RESEARCH_GAP|METHODOLOGY|FINDING`) with `result_data`, `evidence_references` (`JSONB`), and bounded `confidence_score`.

---

## 3. Vector Column & pgvector Index Strategy

- **Extension Schema**: `vector` (`0.8.2`) resides in Supabase's `extensions` schema. Both `build_async_engine` and `alembic/env.py` configure `server_settings={"search_path": "ai_schema, extensions"}`.
- **Configurable Dimension**: `Settings.embedding_dimensions` (`EMBEDDING_DIMENSIONS` / `AI_EMBEDDING_DIMENSIONS`, bounded `1..2000`, default `1536`) controls `Vector(dim)` in both `ChunkEmbedding` and migration `004`.
  - **HNSW Dimension Limit Note:** Standard pgvector `vector` HNSW indexes support up to `2000` dimensions (sufficient for `384`, `768`, `1024`, and `1536`). Models above `2000` dimensions require `halfvec` casting or dimension reduction before indexing.
  - **Wire Encoding with SQLAlchemy + `asyncpg`:** `pgvector.sqlalchemy.Vector` serializes/deserializes vectors via `Vector._to_db` / `Vector._from_db` text format inside SQLAlchemy `bind_processor`/`result_processor`; therefore `pgvector.asyncpg.register_vector` is intentionally *not* attached to the SQLAlchemy engine.
- **Selected Vector Index:** Single **HNSW** index (`idx_chunk_embeddings_hnsw`) with explicit `extensions.vector_cosine_ops`:
  ```sql
  CREATE INDEX idx_chunk_embeddings_hnsw
  ON ai_schema.chunk_embeddings
  USING hnsw (embedding extensions.vector_cosine_ops);
  ```
  - **Why HNSW over IVFFlat:** HNSW builds an incremental navigable graph without requiring training data when tables are initially empty, avoids stale cluster centroids as PDFs are uploaded incrementally, and provides strong recall-vs-latency behavior out of the box.
  - **Trade-off:** Higher index build time and memory footprint than IVFFlat; if memory becomes constrained under the Supabase free/starter tier at large chunk counts, HNSW parameters (`m`, `ef_construction`) or dedicated vector storage (e.g., Qdrant via the `VectorStore` abstraction) can be evaluated without modifying Core tables.

---

## 4. Runtime Integration, Repositories & Isolation

- **Engine & Session Management (`app/core/database.py` & `app/database/session.py`)**:
  - Runtime connections use `AI_DB_USER` (`researchmate_ai_user`) with pooled connections (`pool_size=5`, `max_overflow=5`, `pool_pre_ping=True`, `pool_recycle=300`).
  - Migration connections use `AI_MIGRATION_DB_USER` (`researchmate_ai_migrator`) with `NullPool`.
  - FastAPI attaches `app.state.db_session_factory` in `lifespan` and exposes `get_db` (raising `503 DATABASE_UNAVAILABLE` via `AIServiceException` if unconfigured, without leaking credentials).
- **Async Repositories (`app/database/repositories/`)**:
  - `DocumentRepository`, `ChunkRepository` (enforcing explicit `authorized_document_ids` filtering on chunk lookups), `EmbeddingRepository`, `AIJobRepository`.
- **Role Isolation Verified Against Live Supabase**:
  - `researchmate_ai_user` executes `SELECT/INSERT/UPDATE/DELETE` on `ai_schema` tables and is denied DDL (`CREATE`/`ALTER` in `ai_schema`, `CREATE` in `public`) and denied access to `core_schema`.
  - `researchmate_ai_migrator` owns all 16 `ai_schema` tables and is denied access to `core_schema`.
  - `researchmate_core_user` and `researchmate_core_migrator` are denied access to `ai_schema`.
  - `alembic check` passes with `No new upgrade operations detected.` (`env.py` restricts inspection to `ai_schema` and sets `dialect.default_schema_name = "public"` during reflection so `ai_schema` is never collapsed into `None`).

---

## 5. Known Limitations & Future Considerations

1. **Embedding Model Finalization:** Changing `EMBEDDING_DIMENSIONS` after `004_create_embedding_tables` has been applied requires a subsequent `ALTER TABLE` / replacement migration (and HNSW index rebuild) when selecting a non-1536 embedding model.
2. **Supavisor Pooler Usage:** Keep SQLAlchemy `pool_size` small (`<= 5`) when running alongside Spring Boot (`maximum-pool-size: 5`) within Supabase session pooler limits.
3. **Celery & RAG Pipelines Deferred:** PDF parsing, chunking, embedding generation, `VectorStore` retrieval, and LLM orchestration belong to Prompts 09 and 10.
