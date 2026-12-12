# 02 – AI Database Design

## ResearchMate – AI Research Paper Assistant

**Document:** AI Database Design  
**Database:** PostgreSQL  
**Schema:** `ai_schema`  
**Database Owner:** Python AI Service (FastAPI)  
**Migration Tool:** Alembic  
**Vector Storage:** pgvector (initial implementation)  
**Status:** Proposed Design

---

# 1. Overview

This document defines the database structure owned by the ResearchMate Python AI Service.

The AI Service is responsible for:

- PDF document processing.
- Text extraction and page management.
- Document chunking.
- Embedding generation and storage.
- Full-text and vector search.
- Hybrid retrieval and reranking.
- Research paper analysis.
- Knowledge graph construction.
- AI processing job execution.
- Retrieval and generation traceability.

Unlike the Core Database, which manages users, workspaces, papers, and conversations, the AI Database stores information required to process and understand research documents.

## 1.1 Database Technology

| Component | Technology |
|---|---|
| Database | PostgreSQL |
| Schema | `ai_schema` |
| Vector extension | pgvector |
| Migration tool | Alembic |
| ORM | SQLAlchemy |
| Primary key | UUID |
| Flexible metadata | JSONB |
| Full-text search | PostgreSQL Full-Text Search |
| Background processing | Celery |
| Cache and coordination | Redis |

## 1.2 Database Ownership

The Python AI Service exclusively owns `ai_schema`.

| Service | Database Responsibility |
|---|---|
| Java Core Backend | Owns `core_schema` |
| Python AI Service | Owns `ai_schema` |
| Frontend | Does not access either database directly |

Java and Python communicate through authenticated internal REST APIs.

**Important:** Python must not directly modify Java-owned tables. Similarly, Java should not directly query or modify Python-owned tables.

---

# 2. Database Design Principles

The AI database follows these principles:

1. **Document Version Awareness:** Every processed document must reference a specific PDF version.
2. **Reproducibility:** Store processing configuration and model information to understand how results were generated.
3. **Traceability:** Every retrieved chunk should be traceable to its original document and page.
4. **Modularity:** Keep embedding generation, vector storage, retrieval, and LLM generation independent.
5. **Reprocessing Support:** Documents should be reprocessed when parsing, chunking, or embedding configurations change.
6. **Efficient Retrieval:** Support vector search, full-text search, metadata filtering, and reranking.
7. **Workspace Isolation:** AI retrieval must only operate on resources authorized by the Core Backend.
8. **Scalability:** Design tables so high-volume embedding and retrieval data can be indexed and managed independently.

---

# 3. Database Schema Organization

Initially, both services use one PostgreSQL database with separate logical schemas.

```text
researchmate_db
│
├── core_schema
│   ├── users
│   ├── workspaces
│   ├── papers
│   ├── paper_files
│   ├── conversations
│   └── literature_reviews
│
└── ai_schema
    ├── ai_documents
    ├── document_pages
    ├── document_processing_runs
    ├── document_chunks
    ├── embedding_models
    ├── chunk_embeddings
    ├── ai_processing_jobs
    ├── paper_extractions
    ├── ai_query_runs
    ├── retrieval_results
    ├── graph_nodes
    ├── graph_edges
    ├── graph_evidence
    ├── analysis_runs
    └── analysis_results
```

The AI schema contains 15 primary tables organized into six functional modules.

---

# 4. Document Management

This module manages the AI representation of uploaded research papers.

The Core Backend stores paper metadata and PDF storage references. The AI Service stores processing-related information and extracted document content.

## 4.1 `ai_documents`

Represents a PDF file version registered with the AI Service.

A record corresponds to a specific `paper_file_id` from the Core Database.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | AI document identifier |
| paper_id | UUID | NOT NULL | External Core paper ID |
| paper_file_id | UUID | UNIQUE, NOT NULL | External Core PDF file ID |
| original_filename | VARCHAR(255) | NOT NULL | Original filename |
| storage_provider | VARCHAR(50) | NOT NULL | Object storage provider |
| storage_bucket | VARCHAR(255) | NOT NULL | Storage bucket |
| storage_key | TEXT | NOT NULL | Object storage key |
| checksum_sha256 | CHAR(64) | NOT NULL | PDF checksum |
| mime_type | VARCHAR(100) | NOT NULL | Document MIME type |
| file_size_bytes | BIGINT | NOT NULL | File size |
| page_count | INTEGER | NULL | Total pages |
| language | VARCHAR(50) | NULL | Detected document language |
| document_status | VARCHAR(30) | NOT NULL | Processing status |
| active_processing_run_id | UUID | NULL | Current processing run |
| metadata | JSONB | NULL | Additional document metadata |
| created_at | TIMESTAMPTZ | NOT NULL | Registration time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |

Suggested statuses:

`REGISTERED`, `PROCESSING`, `COMPLETED`, `FAILED`, `REPROCESSING`

**Responsibilities:**

- Maintains the AI-side identity of each PDF version.
- Connects extracted content to the original Core paper and PDF file.
- Tracks the latest processing state.
- Provides a reference for document chunks and embeddings.

**Important:**

`paper_id` and `paper_file_id` are external identifiers from `core_schema`. They do not have foreign keys to Core tables.

Python must receive and validate authorized document references through its internal API contract.

## 4.2 `document_pages`

Stores extracted text and metadata for individual PDF pages.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Page record identifier |
| document_id | UUID | FK → ai_documents.id | Associated document |
| page_number | INTEGER | NOT NULL | Original PDF page number |
| extracted_text | TEXT | NULL | Extracted page text |
| extraction_status | VARCHAR(30) | NOT NULL | Extraction status |
| extraction_method | VARCHAR(50) | NULL | Extraction method |
| metadata | JSONB | NULL | Page-level metadata |
| created_at | TIMESTAMPTZ | NOT NULL | Extraction time |

**Constraint:** UNIQUE (`document_id`, `page_number`)

Possible extraction methods:

- `PYMUPDF`
- `PDFPLUMBER`
- `OCR`

The extraction implementation can change without changing the document's Core Database record.

**Why store page-level text?**

Page-level extraction makes it easier to:

- Preserve source page numbers.
- Debug parsing failures.
- Generate page-aware citations.
- Recreate chunks without downloading and parsing the PDF again.

---

# 5. Document Processing & Chunking

This module manages document processing runs and extracted chunks.

## 5.1 `document_processing_runs`

Stores each processing attempt for a document.

A document can have multiple processing runs because parsing, chunking, or embedding configurations may change.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Processing run identifier |
| document_id | UUID | FK → ai_documents.id | Associated document |
| run_number | INTEGER | NOT NULL | Processing attempt number |
| parser_name | VARCHAR(100) | NULL | Parser used |
| parser_version | VARCHAR(100) | NULL | Parser version |
| chunking_strategy | VARCHAR(100) | NULL | Chunking method |
| chunk_size | INTEGER | NULL | Configured chunk size |
| chunk_overlap | INTEGER | NULL | Configured overlap |
| status | VARCHAR(30) | NOT NULL | Processing status |
| error_message | TEXT | NULL | Failure details |
| processing_config | JSONB | NULL | Full processing configuration |
| started_at | TIMESTAMPTZ | NULL | Processing start time |
| completed_at | TIMESTAMPTZ | NULL | Processing completion time |
| created_at | TIMESTAMPTZ | NOT NULL | Record creation time |

Suggested statuses:

`QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED`

**Responsibilities:**

- Tracks document processing history.
- Records parser and chunking configuration.
- Supports reprocessing and debugging.
- Helps reproduce earlier processing results.

**Constraint:** UNIQUE (`document_id`, `run_number`)

## 5.2 `document_chunks`

Stores extracted and processed text chunks.

Chunking is an important part of the RAG pipeline because the quality of retrieval depends heavily on how documents are divided.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Chunk identifier |
| document_id | UUID | FK → ai_documents.id | Associated document |
| processing_run_id | UUID | FK → document_processing_runs.id | Processing run |
| chunk_index | INTEGER | NOT NULL | Chunk position |
| content | TEXT | NOT NULL | Extracted chunk text |
| token_count | INTEGER | NULL | Estimated token count |
| start_page | INTEGER | NULL | Starting page |
| end_page | INTEGER | NULL | Ending page |
| section_title | VARCHAR(255) | NULL | Section heading |
| chunk_type | VARCHAR(50) | NULL | Content category |
| metadata | JSONB | NULL | Additional chunk metadata |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

**Constraint:** UNIQUE (`processing_run_id`, `chunk_index`)

Suggested chunk types:

- `TITLE`
- `ABSTRACT`
- `INTRODUCTION`
- `METHODOLOGY`
- `RESULTS`
- `CONCLUSION`
- `REFERENCES`
- `GENERAL`

The chunking pipeline should preserve:

- Original page numbers.
- Section information.
- Text order.
- Source document identity.
- Processing run identity.

**Important:** Do not overwrite chunks from previous processing runs. New processing runs should create new chunk records.

This allows the system to compare processing configurations and retain references used by previous AI responses.

---

# 6. Embedding Management

This module stores embedding model configurations and vector representations of document chunks.

## 6.1 `embedding_models`

Maintains information about embedding models used by ResearchMate.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Model identifier |
| provider | VARCHAR(100) | NOT NULL | Model provider |
| model_name | VARCHAR(150) | NOT NULL | Model name |
| model_version | VARCHAR(100) | NULL | Model version |
| dimensions | INTEGER | NOT NULL | Vector dimensions |
| distance_metric | VARCHAR(30) | NOT NULL | Similarity metric |
| is_active | BOOLEAN | DEFAULT TRUE | Active model status |
| configuration | JSONB | NULL | Additional model configuration |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

Example model metadata:

```json
{
  "provider": "example-provider",
  "model_name": "example-embedding-model",
  "dimensions": 1536,
  "distance_metric": "cosine"
}
```

The values above are illustrative, not a commitment to a particular provider or model.

**Responsibilities:**

- Tracks embedding model information.
- Identifies which model generated each vector.
- Supports embedding model changes.
- Helps prevent incompatible vectors from being compared.

## 6.2 `chunk_embeddings`

Stores vector embeddings generated from document chunks.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Embedding identifier |
| chunk_id | UUID | FK → document_chunks.id | Associated chunk |
| embedding_model_id | UUID | FK → embedding_models.id | Embedding model |
| embedding | VECTOR(1536) | NOT NULL | Vector representation |
| created_at | TIMESTAMPTZ | NOT NULL | Generation time |

**Constraint:** UNIQUE (`chunk_id`, `embedding_model_id`)

The `VECTOR(1536)` dimension is a placeholder example (e.g., matching 1536-dim API models; local models such as `BAAI/bge-base-en-v1.5` use `768` and `BAAI/bge-large-en-v1.5` use `1024`). The actual dimension must match the selected embedding model.

### Important Vector Dimension Decision (Pre-Migration Gate)

pgvector requires a fixed vector dimension for a typed vector column (`VECTOR(n)`), and HNSW indexes are tied to that column definition.

**Pre-migration gate:** Before generating or applying `004_create_embedding_tables.py`:

1. Select the initial embedding model and record it in configuration/environment variables.
2. Confirm its exact output dimension.
3. Define `chunk_embeddings.embedding` with that exact `VECTOR(n)` dimension.
4. Create the corresponding vector index (`vector_cosine_ops` / `vector_ip_ops` / `vector_l2_ops`).
5. Ensure query embedding generation uses the exact same active `embedding_model_id` and dimension.

If future models use different dimensions, possible approaches include:

- Separate embedding tables for different dimensions.
- Separate vector columns for supported model families.
- Separate vector collections in a dedicated vector database.

Do not compare embeddings from incompatible models.

### Vector Index

For cosine similarity, an initial HNSW index can be created:

```sql
CREATE INDEX idx_chunk_embeddings_hnsw
ON ai_schema.chunk_embeddings
USING hnsw (embedding vector_cosine_ops);
```

The final index should be benchmarked using actual document volume and query workloads.

---

# 7. AI Processing Jobs

The Java Core Backend tracks application-level jobs through `core_schema.processing_jobs`.

The Python AI Service maintains its own internal execution records.

## 7.1 `ai_processing_jobs`

Tracks internal AI processing tasks.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | AI job identifier |
| core_job_id | UUID | NOT NULL | External Core job identifier |
| document_id | UUID | FK → ai_documents.id, NULL | Related document |
| job_type | VARCHAR(50) | NOT NULL | AI operation |
| status | VARCHAR(30) | NOT NULL | Execution status |
| retry_count | INTEGER | DEFAULT 0 | Retry count |
| max_retries | INTEGER | DEFAULT 3 | Retry limit |
| progress | INTEGER | DEFAULT 0 | Progress percentage |
| worker_id | VARCHAR(150) | NULL | Worker identifier |
| error_code | VARCHAR(100) | NULL | Error identifier |
| error_message | TEXT | NULL | Failure details |
| input_metadata | JSONB | NULL | Job input |
| output_metadata | JSONB | NULL | Job output |
| started_at | TIMESTAMPTZ | NULL | Execution start |
| completed_at | TIMESTAMPTZ | NULL | Execution completion |
| created_at | TIMESTAMPTZ | NOT NULL | Job creation time |

Suggested job types:

- `DOCUMENT_PARSING`
- `DOCUMENT_CHUNKING`
- `EMBEDDING_GENERATION`
- `KNOWLEDGE_GRAPH_BUILD`
- `PAPER_ANALYSIS`

Suggested statuses:

`QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED`

**Responsibilities:**

- Tracks Python worker execution.
- Records retries and processing failures.
- Stores AI-specific job information.
- Helps coordinate progress updates with Java.

`core_job_id` is an external reference. It must not have a foreign key to the Core Database.

**Important:** Celery and Redis manage task delivery and execution coordination. The database remains the durable record of job execution state.

---

# 8. Paper Analysis

This module stores structured information extracted from academic papers.

Instead of repeatedly extracting the same information during every RAG query, ResearchMate can maintain structured paper-level analysis.

## 8.1 `paper_extractions`

Stores structured information extracted from research papers.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Extraction identifier |
| document_id | UUID | FK → ai_documents.id | Associated document |
| processing_run_id | UUID | FK → document_processing_runs.id | Processing run |
| extraction_type | VARCHAR(50) | NOT NULL | Extracted information type |
| extracted_data | JSONB | NOT NULL | Structured extracted data |
| model_provider | VARCHAR(100) | NULL | LLM provider |
| model_name | VARCHAR(150) | NULL | Model used |
| status | VARCHAR(30) | NOT NULL | Extraction status |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

Suggested extraction types:

- `RESEARCH_OBJECTIVE`
- `METHODOLOGY`
- `DATASET`
- `EXPERIMENTAL_SETUP`
- `RESULTS`
- `CONTRIBUTIONS`
- `LIMITATIONS`
- `FUTURE_WORK`

Example extracted data:

```json
{
  "research_objective": "Evaluate the proposed approach.",
  "methodology": "Experimental comparison",
  "datasets": ["Dataset A", "Dataset B"],
  "key_findings": [
    "The proposed method improved the reported metric."
  ],
  "limitations": [
    "The evaluation was limited to selected datasets."
  ]
}
```

The example is illustrative. Actual extracted content must be grounded in the paper.

**Important:**

- Extracted information must retain its source evidence.
- Store page or chunk references within the JSON structure.
- Do not treat an LLM-generated summary as verified factual information without evidence.

---

# 9. RAG Query & Retrieval Tracking

This module stores retrieval execution details for debugging, evaluation, and reproducibility.

The actual user conversations and messages remain owned by the Core Backend.

## 9.1 `ai_query_runs`

Stores AI retrieval and generation execution records.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | AI query identifier |
| core_message_id | UUID | NOT NULL | External Core message identifier |
| workspace_id | UUID | NOT NULL | External Core workspace identifier |
| requested_by | UUID | NOT NULL | External Core user identifier |
| query_text | TEXT | NOT NULL | Original user query |
| rewritten_query | TEXT | NULL | Rewritten query |
| embedding_model_id | UUID | FK → embedding_models.id, NULL | Query embedding model |
| llm_provider | VARCHAR(100) | NULL | LLM provider |
| llm_model | VARCHAR(150) | NULL | LLM model |
| retrieval_config | JSONB | NULL | Retrieval configuration |
| generation_config | JSONB | NULL | Generation configuration |
| status | VARCHAR(30) | NOT NULL | Query execution status |
| execution_time_ms | BIGINT | NULL | Total execution time |
| created_at | TIMESTAMPTZ | NOT NULL | Query creation time |
| completed_at | TIMESTAMPTZ | NULL | Completion time |

Suggested statuses:

`PROCESSING`, `COMPLETED`, `FAILED`

**Responsibilities:**

- Records how a RAG query was processed.
- Tracks model and retrieval configuration.
- Helps debug incorrect or incomplete answers.
- Supports retrieval quality evaluation.

`core_message_id`, `workspace_id`, and `requested_by` are external Core identifiers, not foreign keys.

## 9.2 `retrieval_results`

Stores chunks retrieved during an individual AI query.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Retrieval result identifier |
| query_run_id | UUID | FK → ai_query_runs.id | Associated query |
| chunk_id | UUID | FK → document_chunks.id | Retrieved chunk |
| retrieval_method | VARCHAR(50) | NOT NULL | Retrieval method |
| vector_score | NUMERIC(12,8) | NULL | Vector similarity score |
| keyword_score | NUMERIC(12,8) | NULL | Full-text score |
| fusion_score | NUMERIC(12,8) | NULL | Combined retrieval score |
| rerank_score | NUMERIC(12,8) | NULL | Reranking score |
| final_rank | INTEGER | NOT NULL | Final retrieval rank |
| selected_for_context | BOOLEAN | DEFAULT FALSE | Whether used in LLM context |
| metadata | JSONB | NULL | Additional retrieval information |
| created_at | TIMESTAMPTZ | NOT NULL | Retrieval time |

Suggested retrieval methods:

- `VECTOR`
- `KEYWORD`
- `HYBRID`

**Responsibilities:**

- Tracks which chunks were retrieved.
- Stores ranking information.
- Helps evaluate hybrid retrieval.
- Supports debugging incorrect citations.

The query run and its retrieval results provide an internal trace of the RAG pipeline.

---

# 10. Knowledge Graph

This module stores entities and relationships extracted from research papers.

The Knowledge Graph helps ResearchMate identify connections across papers, methodologies, datasets, concepts, and research findings.

## 10.1 `graph_nodes`

Stores entities represented in the knowledge graph.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Graph node identifier |
| node_type | VARCHAR(50) | NOT NULL | Entity category |
| canonical_name | VARCHAR(255) | NOT NULL | Normalized entity name |
| description | TEXT | NULL | Entity description |
| normalized_key | VARCHAR(255) | NOT NULL | Normalized matching key |
| properties | JSONB | NULL | Additional entity properties |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |

Suggested node types:

- `CONCEPT`
- `METHOD`
- `MODEL`
- `DATASET`
- `METRIC`
- `AUTHOR`
- `INSTITUTION`
- `RESEARCH_PROBLEM`

Example node:

```json
{
  "node_type": "METHOD",
  "canonical_name": "Transformer",
  "normalized_key": "transformer",
  "properties": {
    "field": "Deep Learning"
  }
}
```

**Design consideration:**

Graph entities may be shared across multiple research papers.

The graph should not create a separate identical node every time an entity appears in another paper.

Entity normalization and duplicate resolution should be handled by the graph-processing layer.

## 10.2 `graph_edges`

Stores relationships between graph nodes.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Edge identifier |
| source_node_id | UUID | FK → graph_nodes.id | Source node |
| target_node_id | UUID | FK → graph_nodes.id | Target node |
| relationship_type | VARCHAR(100) | NOT NULL | Relationship category |
| weight | NUMERIC(8,4) | NULL | Relationship strength |
| properties | JSONB | NULL | Additional relationship information |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

Example relationship types:

- `USES`
- `IMPROVES`
- `EXTENDS`
- `COMPARED_WITH`
- `BASED_ON`
- `EVALUATED_ON`
- `ADDRESSES`

Example:

```text
Transformer
     |
     | USED_FOR
     v
Machine Translation
```

**Constraint:** Prevent duplicate relationships according to the selected relationship identity policy.

For directed relationships, source and target ordering matters.

## 10.3 `graph_evidence`

Stores the source evidence supporting graph nodes and relationships.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Evidence identifier |
| node_id | UUID | FK → graph_nodes.id, NULL | Related node |
| edge_id | UUID | FK → graph_edges.id, NULL | Related edge |
| document_id | UUID | FK → ai_documents.id | Source document |
| chunk_id | UUID | FK → document_chunks.id | Supporting chunk |
| evidence_text | TEXT | NOT NULL | Supporting text snapshot |
| confidence_score | NUMERIC(5,4) | NULL | Extraction confidence |
| created_at | TIMESTAMPTZ | NOT NULL | Evidence creation time |

A graph evidence record should reference either a node or an edge, not both.

**Important:**

Every important graph relationship should have supporting evidence.

This allows ResearchMate to explain why two research concepts or methods are connected instead of presenting unsupported relationships.

---

# 11. Research Analysis

This module manages higher-level research analysis operations, including cross-paper comparison and potential research-gap identification.

## 11.1 `analysis_runs`

Stores individual research analysis executions.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Analysis identifier |
| core_job_id | UUID | NOT NULL | External Core job identifier |
| workspace_id | UUID | NOT NULL | External Core workspace identifier |
| analysis_type | VARCHAR(50) | NOT NULL | Analysis category |
| requested_by | UUID | NOT NULL | External Core user identifier |
| research_question | TEXT | NULL | Research question |
| configuration | JSONB | NULL | Analysis configuration |
| status | VARCHAR(30) | NOT NULL | Analysis status |
| model_provider | VARCHAR(100) | NULL | LLM provider |
| model_name | VARCHAR(150) | NULL | LLM model |
| started_at | TIMESTAMPTZ | NULL | Start time |
| completed_at | TIMESTAMPTZ | NULL | Completion time |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

Suggested analysis types:

- `PAPER_COMPARISON`
- `METHODOLOGY_ANALYSIS`
- `FINDING_COMPARISON`
- `RESEARCH_GAP_ANALYSIS`
- `THEMATIC_ANALYSIS`

## 11.2 `analysis_results`

Stores the results generated by analysis runs.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Result identifier |
| analysis_run_id | UUID | FK → analysis_runs.id | Associated analysis |
| result_type | VARCHAR(50) | NOT NULL | Result category |
| result_data | JSONB | NOT NULL | Structured result |
| evidence_references | JSONB | NULL | Supporting document and chunk references |
| confidence_score | NUMERIC(5,4) | NULL | Confidence estimate |
| created_at | TIMESTAMPTZ | NOT NULL | Result creation time |

Example result types:

- `COMPARISON`
- `THEME`
- `RESEARCH_GAP`
- `METHODOLOGY`
- `FINDING`

**Important:**

Research-gap analysis must distinguish between:

- A potential gap in the papers currently analyzed.
- A gap supported by a broader literature review.
- A genuinely novel research contribution.

The AI Service must not claim that a research gap is novel merely because it was not found in the currently uploaded papers.

---

# 12. Entity Relationship Diagram

The following diagram shows the major relationships inside the AI database.

```mermaid
erDiagram
    ai_documents ||--o{ document_pages : contains
    ai_documents ||--o{ document_processing_runs : processed_by
    ai_documents ||--o{ document_chunks : contains
    ai_documents ||--o{ paper_extractions : analyzed_by
    ai_documents ||--o{ ai_processing_jobs : processed_by

    document_processing_runs ||--o{ document_chunks : generates
    document_processing_runs ||--o{ paper_extractions : generates

    document_chunks ||--o{ chunk_embeddings : represented_by
    embedding_models ||--o{ chunk_embeddings : generates

    ai_processing_jobs ||--o{ document_processing_runs : executes

    ai_query_runs ||--o{ retrieval_results : retrieves
    document_chunks ||--o{ retrieval_results : returned_in

    embedding_models ||--o{ ai_query_runs : used_by

    graph_nodes ||--o{ graph_edges : source
    graph_nodes ||--o{ graph_edges : target

    graph_nodes ||--o{ graph_evidence : supported_by
    graph_edges ||--o{ graph_evidence : supported_by
    ai_documents ||--o{ graph_evidence : sourced_from
    document_chunks ||--o{ graph_evidence : supported_by

    analysis_runs ||--o{ analysis_results : produces
```

---

# 13. Retrieval Architecture & Storage Strategy

ResearchMate requires more than vector similarity search.

The initial retrieval system should support:

1. Dense vector retrieval.
2. Keyword-based retrieval.
3. Metadata filtering.
4. Hybrid retrieval.
5. Result fusion.
6. Reranking.

## 13.1 Vector Retrieval

Vector embeddings are generated from document chunks.

The query is converted into an embedding using the same compatible embedding model.

The system retrieves semantically similar chunks using pgvector.

Example:

```sql
SELECT
    chunk_id,
    embedding <=> :query_embedding AS distance
FROM ai_schema.chunk_embeddings
WHERE embedding_model_id = :embedding_model_id
ORDER BY embedding <=> :query_embedding
LIMIT 20;
```

The exact query should also apply the appropriate authorized document scope and processing-run filters.

## 13.2 Keyword Retrieval

PostgreSQL Full-Text Search can be used for keyword-based retrieval.

An initial implementation can calculate the search vector at query time from chunk content:

```sql
SELECT
    id,
    ts_rank(
        to_tsvector('english', content),
        plainto_tsquery('english', :query)
    ) AS score
FROM ai_schema.document_chunks
WHERE to_tsvector('english', content)
      @@ plainto_tsquery('english', :query)
ORDER BY score DESC
LIMIT 20;
```

For larger datasets, consider storing a generated or maintained `tsvector` column and indexing it with GIN.

Language-aware search configurations should be used when supporting non-English papers.

## 13.3 Hybrid Retrieval

The initial hybrid retrieval workflow:

```text
                 User Query
                     |
             Query Processing
                     |
          +----------+----------+
          |                     |
     Vector Search         Keyword Search
          |                     |
          +----------+----------+
                     |
               Result Fusion
                     |
              RRF Ranking
                     |
                 Reranking
                     |
              Context Selection
                     |
              LLM Generation
                     |
             Evidence Citations
```

Reciprocal Rank Fusion (RRF) can combine rankings from different retrieval methods.

This helps retrieve documents that may be relevant through semantic similarity or exact keyword matching.

## 13.4 Vector Storage Abstraction

Python should not couple the complete RAG pipeline directly to pgvector.

Create a vector-store interface.

Example:

```python
from abc import ABC, abstractmethod

class VectorStore(ABC):

    @abstractmethod
    async def add_embeddings(self, embeddings):
        pass

    @abstractmethod
    async def search(
        self,
        query_embedding,
        filters,
        limit
    ):
        pass

    @abstractmethod
    async def delete_by_document(self, document_id):
        pass
```

Initial implementation:

```text
VectorStore
    |
    +── PgVectorStore
    |
    +── QdrantStore (future)
    |
    +── OtherVectorStore (future)
```

The retrieval service should depend on the interface rather than a specific vector database implementation.

**Initial decision:** Start with pgvector. Consider Qdrant when measured workload, filtering requirements, or operational constraints justify a separate vector database.

---

# 14. Workspace Isolation & Authorization

Although the AI database does not own users or workspaces, it must support secure workspace-scoped retrieval.

The Core Backend is responsible for determining which papers and documents a user can access.

## 14.1 Authorization Flow

```text
Frontend
   |
   v
Java Core Backend
   |
   | Verify user authentication
   | Verify workspace membership
   | Resolve accessible paper files
   |
   v
Python AI Service
   |
   | Receive authorized document scope
   | Apply document filters
   | Execute retrieval
   |
   v
Return evidence-backed results
```

## 14.2 Important Security Rules

1. Never trust a workspace ID supplied directly by the frontend.
2. Java must verify workspace membership before initiating AI operations.
3. Python must accept document/paper IDs only through authenticated internal requests with an explicit authorized scope list resolved by Java from `core_schema.workspace_papers`.
4. Retrieval queries must always apply the authorized `paper_id` / `document_id` filter (`ai_documents` does not store `workspace_id`, so Python must reject queries with an empty authorized paper scope rather than scanning all documents).
5. Python must not allow a user to retrieve chunks simply by guessing a document or chunk UUID.
6. Object storage access must use controlled service credentials or short-lived authorized URLs.
7. Internal APIs must be authenticated and restricted to trusted services.

**Important:** Shared paper metadata does not mean that every workspace can retrieve every paper's chunks.

Authorization must be enforced before retrieval, not after the LLM has generated an answer.

---

# 15. Citation Traceability

Citation traceability is one of ResearchMate's most important features.

Every evidence-backed answer should be traceable to:

- Original paper.
- Specific PDF version.
- Document page.
- Document section.
- Source chunk.
- Supporting text.

The AI Service returns citation metadata to Java.

Example response:

```json
{
  "answer": "The paper proposes an improved retrieval approach.",
  "citations": [
    {
      "paper_id": "core-paper-uuid",
      "paper_file_id": "core-paper-file-uuid",
      "source_chunk_id": "ai-chunk-uuid",
      "page_number": 5,
      "section_title": "Methodology",
      "evidence_text": "Relevant extracted source passage."
    }
  ]
}
```

Java stores the relevant citation information in `message_citations`.

Python maintains the underlying document chunks and retrieval history.

This separation allows citation references to remain understandable even if the AI processing pipeline is updated later.

---

# 16. Indexing Strategy

Indexes should support document lookup, chunk retrieval, embeddings, graph traversal, and job management.

## 16.1 Document Management

```sql
CREATE UNIQUE INDEX idx_ai_documents_paper_file
ON ai_schema.ai_documents (paper_file_id);

CREATE INDEX idx_ai_documents_paper
ON ai_schema.ai_documents (paper_id);

CREATE INDEX idx_document_pages_document
ON ai_schema.document_pages (document_id);

CREATE INDEX idx_processing_runs_document
ON ai_schema.document_processing_runs (document_id);
```

## 16.2 Document Chunks

```sql
CREATE INDEX idx_document_chunks_document
ON ai_schema.document_chunks (document_id);

CREATE INDEX idx_document_chunks_processing_run
ON ai_schema.document_chunks (processing_run_id);

CREATE INDEX idx_document_chunks_section
ON ai_schema.document_chunks (section_title);
```

For full-text search:

```sql
CREATE INDEX idx_document_chunks_fts
ON ai_schema.document_chunks
USING GIN (to_tsvector('english', content));
```

## 16.3 Embeddings

```sql
CREATE INDEX idx_chunk_embeddings_model
ON ai_schema.chunk_embeddings (embedding_model_id);

CREATE INDEX idx_chunk_embeddings_chunk
ON ai_schema.chunk_embeddings (chunk_id);
```

Vector index:

```sql
CREATE INDEX idx_chunk_embeddings_hnsw
ON ai_schema.chunk_embeddings
USING hnsw (embedding vector_cosine_ops);
```

The vector index must match the actual embedding column dimension and selected distance metric.

## 16.4 Jobs & Retrieval

```sql
CREATE INDEX idx_ai_processing_jobs_status
ON ai_schema.ai_processing_jobs (status);

CREATE INDEX idx_ai_processing_jobs_core_job
ON ai_schema.ai_processing_jobs (core_job_id);

CREATE INDEX idx_ai_query_runs_core_message
ON ai_schema.ai_query_runs (core_message_id);

CREATE INDEX idx_retrieval_results_query
ON ai_schema.retrieval_results (query_run_id);
```

## 16.5 Knowledge Graph

```sql
CREATE INDEX idx_graph_edges_source
ON ai_schema.graph_edges (source_node_id);

CREATE INDEX idx_graph_edges_target
ON ai_schema.graph_edges (target_node_id);

CREATE INDEX idx_graph_nodes_type
ON ai_schema.graph_nodes (node_type);

CREATE INDEX idx_graph_evidence_chunk
ON ai_schema.graph_evidence (chunk_id);
```

---

# 17. Data Lifecycle & Reprocessing

AI document processing must support reprocessing without destroying previous results unnecessarily.

## 17.1 Initial Processing

```text
PDF Uploaded
     |
     v
Document Registered
     |
     v
Processing Run Created
     |
     v
Pages Extracted
     |
     v
Chunks Generated
     |
     v
Embeddings Generated
     |
     v
Document Ready for Retrieval
```

## 17.2 Reprocessing

When a parser, chunking strategy, or extraction model changes:

1. Create a new `document_processing_runs` record.
2. Extract the document again if required.
3. Generate a new set of chunks.
4. Generate embeddings for those chunks.
5. Mark the new processing run as completed.
6. Update `ai_documents.active_processing_run_id`.
7. Make the new processing run available for retrieval.

Previous processing runs should be retained according to the data retention policy.

This avoids breaking existing citations and helps compare processing quality.

## 17.3 PDF Version Changes

When a new PDF version is uploaded:

- The Core Backend creates a new `paper_files` record.
- The Python AI Service registers the new `paper_file_id`.
- A new `ai_documents` record is created.
- The new PDF is processed independently.
- Old PDF processing records remain available according to retention rules.

Chunks from different PDF versions must never be mixed without an explicit version-aware retrieval policy.

## 17.4 Deletion

Document deletion must be coordinated between Java and Python.

When a paper is no longer available:

1. Java verifies the deletion request and authorization.
2. Java informs Python through an internal API.
3. Python marks the document for deletion.
4. Associated chunks, embeddings, and graph evidence are cleaned up according to retention policy.
5. Object storage cleanup is coordinated separately.
6. Java records the application-level deletion result.

Historical citation retention and legal deletion requirements must be considered before permanently removing evidence.

---

# 18. Migration Strategy

Alembic manages all Python-owned schema migrations.

Suggested project structure:

```text
backend/
└── ai/
    ├── app/
    │   ├── database/
    │   │   ├── models/
    │   │   │   ├── document.py
    │   │   │   ├── chunk.py
    │   │   │   ├── embedding.py
    │   │   │   ├── processing_job.py
    │   │   │   ├── retrieval.py
    │   │   │   ├── graph.py
    │   │   │   └── analysis.py
    │   │   ├── repositories/
    │   │   └── session.py
    │   │
    │   └── ...
    │
    ├── alembic/
    │   └── versions/
    │       ├── 001_create_ai_schema.py
    │       ├── 002_create_document_tables.py
    │       ├── 003_create_chunk_tables.py
    │       ├── 004_create_embedding_tables.py
    │       ├── 005_create_job_tables.py
    │       ├── 006_create_retrieval_tables.py
    │       ├── 007_create_graph_tables.py
    │       └── 008_create_analysis_tables.py
    │
    ├── alembic.ini
    └── requirements.txt
```

Migration rules:

1. Never modify migrations already applied to a shared environment.
2. Use new migrations for schema changes.
3. Enable the pgvector extension through a controlled database migration or infrastructure setup.
4. Keep Java and Python migrations independent.
5. Use a dedicated database role for the AI Service.
6. Restrict the AI Service database role to `ai_schema` and required extension functionality.
7. Test migrations against a clean database before deployment.

---

# 19. Final AI Database Table Inventory

| No. | Table | Module |
|---:|---|---|
| 1 | ai_documents | Document Management |
| 2 | document_pages | Document Management |
| 3 | document_processing_runs | Document Processing |
| 4 | document_chunks | Document Processing |
| 5 | embedding_models | Embedding Management |
| 6 | chunk_embeddings | Embedding Management |
| 7 | ai_processing_jobs | Job Management |
| 8 | paper_extractions | Paper Analysis |
| 9 | ai_query_runs | RAG Retrieval |
| 10 | retrieval_results | RAG Retrieval |
| 11 | graph_nodes | Knowledge Graph |
| 12 | graph_edges | Knowledge Graph |
| 13 | graph_evidence | Knowledge Graph |
| 14 | analysis_runs | Research Analysis |
| 15 | analysis_results | Research Analysis |
| | **Total** | **15 tables** |

---

# 20. Future Database Considerations

The initial AI database should remain simple enough to develop and operate without unnecessary infrastructure.

Potential future enhancements:

- Separate vector database such as Qdrant.
- Advanced sparse-vector retrieval.
- Dedicated document layout and table extraction storage.
- Multimodal document embeddings.
- Graph database integration if relational graph traversal becomes insufficient.
- Retrieval evaluation datasets.
- Prompt and model version registry.
- Document processing quality metrics.
- Partitioning for high-volume query and retrieval history.
- Dedicated research knowledge base and cross-workspace discovery.

These enhancements should be introduced only when actual product requirements or measured workload justify them.

---

# 21. Conclusion

The ResearchMate AI Database provides the storage foundation for document intelligence and retrieval-augmented generation.

It separates document processing, chunking, embeddings, retrieval, graph construction, and research analysis into independent modules.

The architecture follows three major principles:

1. **Document traceability:** Every chunk and embedding can be traced to a specific PDF version and processing run.
2. **Retrieval modularity:** Vector storage and retrieval implementations can evolve without changing the Core Backend.
3. **Evidence-backed intelligence:** RAG responses, paper analysis, and knowledge graph relationships retain references to their original sources.

The initial implementation uses PostgreSQL and pgvector, with Python FastAPI, SQLAlchemy, Alembic, and Celery.

This design provides a foundation for building ResearchMate's document intelligence and RAG capabilities while keeping the AI Service independent from the Java Core Backend.