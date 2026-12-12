# 03 – Entity Relationship Diagram

## ResearchMate – AI Research Paper Assistant

**Document:** Entity Relationship Diagram  
**Database:** PostgreSQL  
**Schemas:** `core_schema`, `ai_schema`  
**Core Database Owner:** Java Spring Boot  
**AI Database Owner:** Python FastAPI  
**Status:** Proposed Design

---

# 1. Overview

This document presents the combined Entity Relationship Diagram (ERD) for the ResearchMate application.

ResearchMate uses two logically separated database schemas:

1. **Core Database (`core_schema`)** – Manages users, authentication, workspaces, research papers, conversations, literature reviews, and application-level jobs.
2. **AI Database (`ai_schema`)** – Manages PDF processing, extracted pages, chunks, embeddings, retrieval, knowledge graphs, and AI analysis.

Both schemas initially reside in the same PostgreSQL database, but each service owns and manages its respective schema independently.

## 1.1 Database Architecture

```text
                  ResearchMate
                       |
                PostgreSQL Database
                       |
             +---------+---------+
             |                   |
        core_schema          ai_schema
             |                   |
       Java Spring Boot      Python FastAPI
             |                   |
       Application Data      AI Processing Data
             |                   |
             +-------- REST -----+
                  Internal APIs
```

**Important:** Logical relationships between the two schemas are represented through UUID references and API contracts. They are not enforced through cross-service foreign keys.

---

# 2. Core Database Entities

The Core Database contains 27 tables organized into seven modules.

## 2.1 Identity & Authentication

Entities:

- `users`
- `user_identities`
- `refresh_tokens`
- `roles`
- `user_roles`

Relationships:

- One user can have multiple authentication identities.
- One user can have multiple refresh-token records.
- Users can have multiple application roles.
- Each application role can be assigned to multiple users.

```mermaid
erDiagram
    users ||--o{ user_identities : has
    users ||--o{ refresh_tokens : owns
    users ||--o{ user_roles : assigned
    roles ||--o{ user_roles : contains

    users {
        uuid id PK
        varchar email UK
        varchar full_name
        boolean email_verified
        varchar account_status
        timestamptz created_at
    }

    user_identities {
        uuid id PK
        uuid user_id FK
        varchar provider
        varchar provider_subject
        text password_hash
    }

    refresh_tokens {
        uuid id PK
        uuid user_id FK
        text token_hash
        uuid token_family_id
        timestamptz expires_at
        timestamptz revoked_at
    }

    roles {
        uuid id PK
        varchar name UK
        text description
    }

    user_roles {
        uuid user_id PK,FK
        uuid role_id PK,FK
    }
```

---

# 3. Workspace Management ERD

Entities:

- `workspaces`
- `workspace_members`
- `workspace_invitations`

Relationships:

- One user can own multiple workspaces.
- One workspace can have multiple members.
- One user can belong to multiple workspaces.
- One workspace can have multiple invitations.

The many-to-many relationship between users and workspaces is implemented through `workspace_members`.

```mermaid
erDiagram
    users ||--o{ workspaces : owns
    users ||--o{ workspace_members : joins
    workspaces ||--o{ workspace_members : contains
    workspaces ||--o{ workspace_invitations : has
    users ||--o{ workspace_invitations : sends

    workspaces {
        uuid id PK
        varchar name
        text description
        uuid owner_id FK
        varchar visibility
        timestamptz created_at
    }

    workspace_members {
        uuid id PK
        uuid workspace_id FK
        uuid user_id FK
        varchar role
        timestamptz joined_at
    }

    workspace_invitations {
        uuid id PK
        uuid workspace_id FK
        uuid invited_by FK
        varchar invited_email
        varchar role
        text invitation_token_hash
        varchar status
        timestamptz expires_at
    }
```

## 3.1 Workspace Permission Model

Each workspace member has a workspace-specific role.

| Role | Responsibility |
|---|---|
| OWNER | Full workspace control |
| ADMIN | Manage workspace and members |
| EDITOR | Upload papers and manage research |
| VIEWER | Read workspace resources |

Workspace membership controls access to papers, conversations, and literature reviews.

---

# 4. Research Paper Management ERD

Entities:

- `papers`
- `paper_authors`
- `paper_files`
- `workspace_papers`
- `tags`
- `paper_tags`

The shared paper library is a central part of ResearchMate.

A paper is stored once in `papers` and can be associated with multiple workspaces through `workspace_papers`.

```mermaid
erDiagram
    papers ||--o{ paper_authors : has
    papers ||--o{ paper_files : contains
    papers ||--o{ workspace_papers : associated
    workspaces ||--o{ workspace_papers : contains

    workspaces ||--o{ tags : defines
    tags ||--o{ paper_tags : assigned
    workspace_papers ||--o{ paper_tags : tagged

    papers {
        uuid id PK
        text title
        text abstract
        varchar doi
        integer publication_year
        varchar journal
        jsonb metadata
        timestamptz created_at
    }

    paper_authors {
        uuid id PK
        uuid paper_id FK
        varchar author_name
        varchar affiliation
        varchar orcid
        integer author_order
    }

    paper_files {
        uuid id PK
        uuid paper_id FK
        uuid uploaded_by FK
        text storage_key
        char checksum_sha256
        integer version
        boolean is_active
        uuid supersedes_file_id FK
        varchar upload_status
    }

    workspace_papers {
        uuid workspace_id PK,FK
        uuid paper_id PK,FK
        uuid added_by FK
        varchar status
        timestamptz added_at
    }

    tags {
        uuid id PK
        uuid workspace_id FK
        varchar name
        varchar color
    }

    paper_tags {
        uuid workspace_id PK,FK
        uuid paper_id PK,FK
        uuid tag_id PK,FK
    }
```

## 4.1 Shared Paper Relationship

```text
                  papers
                     |
          +----------+----------+
          |                     |
      paper_files           paper_authors
          |
     PDF Versions

                  papers
                     |
              workspace_papers
                     |
           +---------+---------+
           |                   |
       Workspace A         Workspace B
           |                   |
       Workspace Tags      Workspace Tags
```

A paper's metadata and file references are not duplicated when the paper is added to another workspace.

Access is still controlled by workspace membership and the relevant paper association.

## 4.2 Paper Versioning

Each PDF version has a separate `paper_files` record.

```text
papers
  |
  +---- paper_files (Version 1)
  |
  +---- paper_files (Version 2)
  |
  +---- paper_files (Version 3 - Active)
```

Previous versions should remain identifiable because historical citations may refer to a specific PDF version.

---

# 5. Conversations & Chat ERD

Entities:

- `conversations`
- `messages`
- `message_citations`
- `message_feedback`

Relationships:

- One workspace can have multiple conversations.
- One user can create multiple conversations.
- One conversation contains multiple messages.
- One message can have multiple citations.
- One message can receive feedback from multiple users.

```mermaid
erDiagram
    workspaces ||--o{ conversations : contains
    users ||--o{ conversations : creates
    conversations ||--o{ messages : contains
    messages ||--o{ message_citations : references
    messages ||--o{ message_feedback : receives
    users ||--o{ message_feedback : submits

    conversations {
        uuid id PK
        uuid workspace_id FK
        uuid created_by FK
        varchar title
        varchar status
        timestamptz created_at
    }

    messages {
        uuid id PK
        uuid conversation_id FK
        uuid parent_message_id FK
        uuid sender_id FK
        varchar role
        text content
        integer sequence_number
        varchar status
        varchar model_provider
        varchar model_name
    }

    message_citations {
        uuid id PK
        uuid message_id FK
        uuid paper_id FK
        uuid paper_file_id FK
        uuid source_chunk_id
        integer page_number
        text evidence_text
    }

    message_feedback {
        uuid id PK
        uuid message_id FK
        uuid user_id FK
        varchar rating
        text comment
    }
```

**Important:** `source_chunk_id` references a Python-owned AI chunk. It is an external reference, not a foreign key.

---

# 6. Literature Review ERD

Entities:

- `literature_reviews`
- `review_papers`
- `review_sections`
- `review_citations`

Relationships:

- One workspace can contain multiple literature reviews.
- One review can analyze multiple papers.
- One paper can be included in multiple reviews.
- One review can contain multiple sections.
- One section can contain multiple citations.

```mermaid
erDiagram
    workspaces ||--o{ literature_reviews : contains
    users ||--o{ literature_reviews : creates

    literature_reviews ||--o{ review_papers : includes
    papers ||--o{ review_papers : analyzed_in

    literature_reviews ||--o{ review_sections : contains
    review_sections ||--o{ review_sections : parent_of
    review_sections ||--o{ review_citations : references

    papers ||--o{ review_citations : cited
    paper_files ||--o{ review_citations : source_version

    literature_reviews {
        uuid id PK
        uuid workspace_id FK
        uuid created_by FK
        varchar title
        text research_question
        varchar status
        varchar output_format
        text result_storage_key
    }

    review_papers {
        uuid id PK
        uuid review_id FK
        uuid paper_id FK
        uuid paper_file_id FK
    }

    review_sections {
        uuid id PK
        uuid review_id FK
        uuid parent_section_id FK
        varchar title
        text content
        integer section_order
    }

    review_citations {
        uuid id PK
        uuid review_section_id FK
        uuid paper_id FK
        uuid paper_file_id FK
        uuid source_chunk_id
        integer page_number
        text evidence_text
    }
```

A literature review should preserve the specific PDF versions used during analysis.

---

# 7. Job Orchestration ERD

Entities:

- `processing_jobs`
- `job_events`

Relationships:

- One workspace can have multiple processing jobs.
- One user can request multiple jobs.
- One job can produce multiple lifecycle events.

```mermaid
erDiagram
    workspaces ||--o{ processing_jobs : contains
    users ||--o{ processing_jobs : requests
    processing_jobs ||--o{ job_events : generates

    processing_jobs {
        uuid id PK
        uuid workspace_id FK
        uuid requested_by FK
        varchar job_type
        varchar resource_type
        uuid resource_id
        uuid ai_job_id
        varchar idempotency_key
        varchar status
        integer progress
    }

    job_events {
        uuid id PK
        uuid job_id FK
        varchar event_type
        text message
        integer progress
        jsonb metadata
        timestamptz created_at
    }
```

The `ai_job_id` is an external reference to the corresponding Python processing job.

Java tracks the application-level job while Python tracks detailed AI execution.

---

# 8. Usage & Auditing ERD

Entities:

- `user_preferences`
- `usage_events`
- `audit_logs`

```mermaid
erDiagram
    users ||--o| user_preferences : configures
    users ||--o{ usage_events : generates
    workspaces ||--o{ usage_events : associated
    users ||--o{ audit_logs : performs
    workspaces ||--o{ audit_logs : records

    user_preferences {
        uuid user_id PK,FK
        varchar theme
        varchar language
        varchar timezone
        jsonb notification_settings
        jsonb preferences
    }

    usage_events {
        uuid id PK
        uuid user_id FK
        uuid workspace_id FK
        varchar event_type
        varchar resource_type
        uuid resource_id
        numeric quantity
        varchar unit
    }

    audit_logs {
        uuid id PK
        uuid actor_user_id FK
        uuid workspace_id FK
        varchar action
        varchar resource_type
        uuid resource_id
        inet ip_address
    }
```

---

# 9. AI Database Entities

The AI Database contains 15 primary tables organized into six modules.

## 9.1 Document Management

Entities:

- `ai_documents`
- `document_pages`

Relationships:

- One AI document can have multiple extracted pages.
- Each AI document corresponds to a specific PDF version in the Core Database.

```mermaid
erDiagram
    ai_documents ||--o{ document_pages : contains

    ai_documents {
        uuid id PK
        uuid paper_id
        uuid paper_file_id
        varchar original_filename
        text storage_key
        char checksum_sha256
        integer page_count
        varchar document_status
        uuid active_processing_run_id
    }

    document_pages {
        uuid id PK
        uuid document_id FK
        integer page_number
        text extracted_text
        varchar extraction_status
        varchar extraction_method
    }
```

## 9.2 Document Processing & Chunking

Entities:

- `document_processing_runs`
- `document_chunks`

Relationships:

- One AI document can have multiple processing runs.
- One processing run can generate multiple chunks.
- Each chunk belongs to a specific processing run.

```mermaid
erDiagram
    ai_documents ||--o{ document_processing_runs : processed_by
    document_processing_runs ||--o{ document_chunks : generates
    ai_documents ||--o{ document_chunks : contains

    document_processing_runs {
        uuid id PK
        uuid document_id FK
        integer run_number
        varchar parser_name
        varchar parser_version
        varchar chunking_strategy
        integer chunk_size
        integer chunk_overlap
        varchar status
    }

    document_chunks {
        uuid id PK
        uuid document_id FK
        uuid processing_run_id FK
        integer chunk_index
        text content
        integer token_count
        integer start_page
        integer end_page
        varchar section_title
    }
```

## 9.3 Embedding Management

Entities:

- `embedding_models`
- `chunk_embeddings`

Relationships:

- One embedding model can generate multiple chunk embeddings.
- One chunk can have embeddings from multiple compatible model configurations.

```mermaid
erDiagram
    document_chunks ||--o{ chunk_embeddings : represented_by
    embedding_models ||--o{ chunk_embeddings : generates

    embedding_models {
        uuid id PK
        varchar provider
        varchar model_name
        varchar model_version
        integer dimensions
        varchar distance_metric
    }

    chunk_embeddings {
        uuid id PK
        uuid chunk_id FK
        uuid embedding_model_id FK
        vector embedding
        timestamptz created_at
    }
```

The vector dimension is determined by the selected embedding model.

## 9.4 AI Processing Jobs

Entity:

- `ai_processing_jobs`

This table tracks internal Python processing executions.

```mermaid
erDiagram
    ai_documents ||--o{ ai_processing_jobs : processed_by

    ai_processing_jobs {
        uuid id PK
        uuid core_job_id
        uuid document_id FK
        varchar job_type
        varchar status
        integer retry_count
        integer progress
        varchar worker_id
        jsonb input_metadata
        jsonb output_metadata
    }
```

`core_job_id` references the Java Core Backend job identifier through an API-level relationship.

## 9.5 Paper Analysis

Entity:

- `paper_extractions`

Relationships:

- One AI document can have multiple extraction results.
- Each extraction result belongs to a processing run.

```mermaid
erDiagram
    ai_documents ||--o{ paper_extractions : analyzed_by
    document_processing_runs ||--o{ paper_extractions : generates

    paper_extractions {
        uuid id PK
        uuid document_id FK
        uuid processing_run_id FK
        varchar extraction_type
        jsonb extracted_data
        varchar model_provider
        varchar model_name
        varchar status
    }
```

## 9.6 RAG Query & Retrieval

Entities:

- `ai_query_runs`
- `retrieval_results`

Relationships:

- One query run can retrieve multiple chunks.
- One chunk can be retrieved by multiple queries.
- One embedding model can be used by multiple query runs.

```mermaid
erDiagram
    embedding_models ||--o{ ai_query_runs : used_by
    ai_query_runs ||--o{ retrieval_results : retrieves
    document_chunks ||--o{ retrieval_results : returned_in

    ai_query_runs {
        uuid id PK
        uuid core_message_id
        uuid workspace_id
        uuid requested_by
        text query_text
        text rewritten_query
        uuid embedding_model_id FK
        varchar llm_provider
        varchar llm_model
        jsonb retrieval_config
        varchar status
    }

    retrieval_results {
        uuid id PK
        uuid query_run_id FK
        uuid chunk_id FK
        varchar retrieval_method
        numeric vector_score
        numeric keyword_score
        numeric fusion_score
        numeric rerank_score
        integer final_rank
        boolean selected_for_context
    }
```

## 9.7 Knowledge Graph

Entities:

- `graph_nodes`
- `graph_edges`
- `graph_evidence`

Relationships:

- A graph edge connects two graph nodes.
- A node can have multiple supporting evidence records.
- An edge can have multiple supporting evidence records.
- Evidence is linked to source documents and chunks.

```mermaid
erDiagram
    graph_nodes ||--o{ graph_edges : source
    graph_nodes ||--o{ graph_edges : target
    graph_nodes ||--o{ graph_evidence : supported_by
    graph_edges ||--o{ graph_evidence : supported_by
    ai_documents ||--o{ graph_evidence : sourced_from
    document_chunks ||--o{ graph_evidence : supports

    graph_nodes {
        uuid id PK
        varchar node_type
        varchar canonical_name
        varchar normalized_key
        text description
        jsonb properties
    }

    graph_edges {
        uuid id PK
        uuid source_node_id FK
        uuid target_node_id FK
        varchar relationship_type
        numeric weight
        jsonb properties
    }

    graph_evidence {
        uuid id PK
        uuid node_id FK
        uuid edge_id FK
        uuid document_id FK
        uuid chunk_id FK
        text evidence_text
        numeric confidence_score
    }
```

## 9.8 Research Analysis

Entities:

- `analysis_runs`
- `analysis_results`

Relationships:

- One analysis run can produce multiple analysis results.

```mermaid
erDiagram
    analysis_runs ||--o{ analysis_results : produces

    analysis_runs {
        uuid id PK
        uuid core_job_id
        uuid workspace_id
        uuid requested_by
        varchar analysis_type
        text research_question
        jsonb configuration
        varchar status
        varchar model_provider
        varchar model_name
    }

    analysis_results {
        uuid id PK
        uuid analysis_run_id FK
        varchar result_type
        jsonb result_data
        jsonb evidence_references
        numeric confidence_score
    }
```

---

# 10. Combined Core + AI Relationship Model

This section connects the two schemas at the application level.

It is the most important diagram for understanding how ResearchMate operates.

## 10.1 Cross-Schema Relationship Overview

```mermaid
flowchart TB
    subgraph CORE["Core Database - core_schema"]
        U["users"]
        W["workspaces"]
        WM["workspace_members"]
        P["papers"]
        PF["paper_files"]
        WP["workspace_papers"]
        C["conversations"]
        M["messages"]
        MC["message_citations"]
        LR["literature_reviews"]
        RP["review_papers"]
        RC["review_citations"]
        PJ["processing_jobs"]

        U --> W
        U --> WM
        W --> WM
        P --> PF
        P --> WP
        W --> WP
        W --> C
        C --> M
        M --> MC
        W --> LR
        LR --> RP
        RP --> P
        LR --> RC
        PJ --> PF
    end

    subgraph AI["AI Database - ai_schema"]
        D["ai_documents"]
        PG["document_pages"]
        PR["document_processing_runs"]
        CH["document_chunks"]
        EM["embedding_models"]
        CE["chunk_embeddings"]
        AQ["ai_query_runs"]
        RR["retrieval_results"]
        GP["graph_nodes"]
        GE["graph_edges"]
        GV["graph_evidence"]
        AJ["ai_processing_jobs"]

        D --> PG
        D --> PR
        PR --> CH
        CH --> CE
        EM --> CE
        AQ --> RR
        CH --> RR
        GP --> GE
        GP --> GV
        GE --> GV
        AJ --> D
    end

    PF -. "paper_file_id" .-> D
    P -. "paper_id" .-> D
    PJ -. "core_job_id" .-> AJ
    M -. "core_message_id" .-> AQ
    MC -. "source_chunk_id" .-> CH
    RC -. "source_chunk_id" .-> CH
    RP -. "paper_file_id" .-> D

    classDef core fill:#e8f1ff,stroke:#4778b8,color:#172b4d;
    classDef ai fill:#e8f7ef,stroke:#37865c,color:#153b27;

    class U,W,WM,P,PF,WP,C,M,MC,LR,RP,RC,PJ core;
    class D,PG,PR,CH,EM,CE,AQ,RR,GP,GE,GV,AJ ai;
```

**Legend:**

- Solid arrows represent relationships within the same schema.
- Dashed arrows represent logical relationships across service boundaries.
- Cross-schema references are UUIDs exchanged through internal APIs.

---

# 11. Cross-Service Identifier Mapping

The following table defines how Core and AI entities reference each other.

| Core Entity | Core Identifier | AI Entity | AI Reference |
|---|---|---|---|
| `papers` | `id` | `ai_documents` | `paper_id` |
| `paper_files` | `id` | `ai_documents` | `paper_file_id` |
| `processing_jobs` | `id` | `ai_processing_jobs` | `core_job_id` |
| `messages` | `id` | `ai_query_runs` | `core_message_id` |
| `messages` | `id` | `message_citations` | `message_id` |
| `document_chunks` | `id` | `message_citations` | `source_chunk_id` |
| `document_chunks` | `id` | `review_citations` | `source_chunk_id` |
| `paper_files` | `id` | `review_papers` | `paper_file_id` |

The final two citation mappings are represented in the Core tables, while the corresponding chunks are owned by Python.

## 11.1 Why No Cross-Service Foreign Keys?

Cross-service foreign keys would tightly couple Java and Python database ownership.

Keeping external UUID references provides:

- Independent schema migrations.
- Clear service ownership.
- Easier future database separation.
- Independent deployment.
- Reduced risk of accidental cross-service data modification.

The application must validate external references through API contracts and appropriate authorization checks.

---

# 12. Complete PDF Upload Relationship Flow

This diagram shows how a PDF moves through ResearchMate.

```mermaid
sequenceDiagram
    participant F as Frontend
    participant J as Java Core
    participant DB1 as Core Database
    participant S as MinIO
    participant A as Python AI
    participant DB2 as AI Database
    participant R as Redis/Celery

    F->>J: Request PDF upload
    J->>DB1: Create paper and paper_file
    J-->>F: Return presigned upload URL

    F->>S: Upload PDF
    S-->>F: Upload completed

    F->>J: Confirm upload
    J->>DB1: Update upload status

    J->>A: Register document
    A->>DB2: Create ai_documents record
    A->>DB2: Create ai_processing_jobs record

    A->>R: Enqueue processing task
    R-->>A: Worker executes task

    A->>DB2: Store extracted pages
    A->>DB2: Store processing run and chunks
    A->>DB2: Store embeddings

    A-->>J: Processing status update
    J->>DB1: Update processing_jobs
    J-->>F: Notify through SSE
```

The PDF binary remains in object storage.

PostgreSQL stores metadata and references to the file.

---

# 13. Complete RAG Query Relationship Flow

This diagram shows how a user question is converted into an evidence-backed answer.

```mermaid
sequenceDiagram
    participant F as Frontend
    participant J as Java Core
    participant DB1 as Core Database
    participant A as Python AI
    participant DB2 as AI Database
    participant L as LLM Provider

    F->>J: Submit question
    J->>DB1: Validate workspace membership
    J->>DB1: Create user message

    J->>A: Send query and authorized document scope

    A->>DB2: Create ai_query_runs record
    A->>DB2: Generate query embedding
    A->>DB2: Retrieve relevant chunks
    A->>DB2: Store retrieval_results

    A->>L: Generate answer with evidence
    L-->>A: Return answer

    A-->>J: Answer and citation metadata

    J->>DB1: Store assistant message
    J->>DB1: Store message_citations

    J-->>F: Return answer with citations
```

The Core Backend remains responsible for conversation persistence and workspace authorization.

The Python AI Service remains responsible for retrieval and generation.

---

# 14. Complete Literature Review Relationship Flow

A literature review uses multiple papers from a workspace.

```mermaid
flowchart TD
    W["Workspace"]
    LR["Literature Review"]
    RP["Review Papers"]
    P["Research Papers"]
    PF["Selected PDF Versions"]
    D["AI Documents"]
    CH["Document Chunks"]
    E["Evidence Retrieval"]
    AR["Analysis Runs"]
    RES["Analysis Results"]
    SEC["Review Sections"]
    RC["Review Citations"]

    W --> LR
    LR --> RP
    RP --> P
    RP --> PF
    PF -. "paper_file_id" .-> D
    D --> CH
    CH --> E
    E --> AR
    AR --> RES
    RES --> SEC
    SEC --> RC
    RC -. "source_chunk_id" .-> CH
    RC --> P
    RC --> PF
```

The generated review should preserve:

- Papers selected for analysis.
- PDF versions used.
- Analysis configuration.
- Generated sections.
- Evidence supporting important claims.
- Citation references.

---

# 15. Database Ownership Matrix

The following table identifies which service owns each major entity.

| Entity Group | Database | Owner |
|---|---|---|
| Users and authentication | `core_schema` | Java |
| Workspaces and membership | `core_schema` | Java |
| Papers and PDF metadata | `core_schema` | Java |
| PDF binary storage | Object Storage | Storage infrastructure |
| Conversations and messages | `core_schema` | Java |
| Message citations | `core_schema` | Java |
| Literature review projects | `core_schema` | Java |
| Application processing jobs | `core_schema` | Java |
| Extracted document pages | `ai_schema` | Python |
| Document processing runs | `ai_schema` | Python |
| Document chunks | `ai_schema` | Python |
| Embeddings | `ai_schema` | Python |
| AI retrieval history | `ai_schema` | Python |
| Knowledge graph | `ai_schema` | Python |
| AI analysis results | `ai_schema` | Python |
| Internal AI processing jobs | `ai_schema` | Python |

---

# 16. Important Relationship Constraints

The following constraints should be maintained during implementation.

## 16.1 Core Database

- A workspace must have a valid owner.
- A user must not be added to the same workspace more than once.
- A paper can be associated with multiple workspaces.
- A workspace-paper association must be unique.
- A paper can have multiple PDF versions.
- Only one PDF version should be active for a paper at a time.
- Every conversation must belong to a workspace.
- Message sequence numbers must be unique within a conversation.
- A citation must reference a valid message, paper, and PDF version.
- A literature review must belong to a workspace.
- A review-paper association must be unique.
- A paper tag must belong to the same workspace as the associated paper.

## 16.2 AI Database

- Every AI document must reference a valid Core PDF file through an external identifier.
- A document can have multiple processing runs.
- Each chunk must belong to a specific processing run.
- Chunk ordering must be unique within a processing run.
- An embedding must use a compatible embedding model.
- A query run can have multiple retrieval results.
- Every retrieval result must reference a valid chunk.
- Graph evidence must reference a source document and chunk.
- Graph evidence must support either a node or an edge.
- Processing jobs must have valid status transitions.
- Reprocessing must not overwrite previous processing runs.

## 16.3 Cross-Service Relationships

- `paper_id` and `paper_file_id` are external Core identifiers in AI tables.
- `core_job_id` is an external job identifier in AI tables.
- `core_message_id` is an external message identifier in AI tables.
- `source_chunk_id` is an external AI identifier in Core citation tables.
- No direct cross-service foreign keys should be created.

---

# 17. Recommended Implementation Order

The following order reduces dependencies during development.

| Phase | Tables | Objective |
|---|---|---|
| 1 | users, user_identities, refresh_tokens, roles, user_roles | Authentication |
| 2 | workspaces, workspace_members, workspace_invitations | Workspace management |
| 3 | papers, paper_authors, paper_files, workspace_papers, tags, paper_tags | Paper library |
| 4 | conversations, messages, message_citations, message_feedback | AI chat |
| 5 | processing_jobs, job_events | Job coordination |
| 6 | ai_documents, document_pages | Document registration and extraction |
| 7 | document_processing_runs, document_chunks | Processing and chunking |
| 8 | embedding_models, chunk_embeddings | Embedding generation |
| 9 | ai_query_runs, retrieval_results | RAG retrieval |
| 10 | literature_reviews, review_papers, review_sections, review_citations | Literature reviews |
| 11 | graph_nodes, graph_edges, graph_evidence | Knowledge graph |
| 12 | paper_extractions, analysis_runs, analysis_results | Advanced paper analysis |
| 13 | user_preferences, usage_events, audit_logs | Usage and auditing |

This is a development sequence, not a requirement to implement every table before building the first working feature.

---

# 18. Final Architecture Decisions

The combined ERD follows the following decisions.

| Area | Decision |
|---|---|
| Database | PostgreSQL |
| Database organization | One database, two logical schemas |
| Core schema owner | Java Spring Boot |
| AI schema owner | Python FastAPI |
| Core migrations | Flyway |
| AI migrations | Alembic |
| Primary identifiers | UUID |
| PDF storage | MinIO / S3-compatible storage |
| Vector storage | pgvector initially |
| Cross-service references | External UUID references |
| Paper ownership | Shared paper library |
| Chat ownership | Workspace-based conversations |
| PDF versioning | Multiple versions |
| Citation storage | Evidence snapshot + source chunk reference |
| Retrieval | Hybrid vector + keyword search |
| Knowledge graph | PostgreSQL relational tables initially |

---

# 19. Conclusion

The ResearchMate ERD connects the application's core business data with its AI-processing data.

The Core Database manages users, collaboration, papers, conversations, and literature review projects.

The AI Database manages document understanding, embeddings, retrieval, graph construction, and research analysis.

The two schemas communicate through authenticated internal APIs and stable UUID references rather than cross-service foreign keys.

This architecture provides:

1. Clear ownership between Java and Python services.
2. Reusable research papers across workspaces.
3. Traceable PDF versions and source citations.
4. Independent AI processing and retrieval workflows.
5. A modular foundation for future vector database and AI infrastructure changes.

The ERD is the logical reference for implementing the PostgreSQL schemas, Flyway migrations, Alembic migrations, and service-level API contracts.