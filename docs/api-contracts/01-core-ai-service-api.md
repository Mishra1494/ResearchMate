# Core–AI Service API Contract

**File:** `docs/api-contracts/01-core-ai-service-api.md`  
**Project:** ResearchMate – AI Research Paper Assistant  
**Status:** Proposed API Contract  
**Version:** 1.0

---

## 1. Purpose

This document defines the API contract between ResearchMate's two backend services:

1. **Core Backend:** Java Spring Boot
2. **AI Backend:** Python FastAPI

The objective is to establish a clear communication boundary so both services can be developed, tested, and maintained independently.

The contract specifies:

- API endpoints and HTTP methods.
- Request and response structures.
- Service-to-service authentication.
- PDF ingestion and processing.
- RAG query execution.
- Literature review generation.
- Asynchronous job management.
- Error handling and retry policies.
- Security and data ownership.

## 2. Service Responsibilities

### 2.1 Core Backend – Java Spring Boot

The Core Backend owns application-level business logic.

Responsibilities:

- User authentication and authorization.
- Workspace and membership management.
- Paper metadata and file management.
- Conversation and message management.
- Upload coordination.
- AI request orchestration.
- Processing job tracking.
- Usage limits and subscription management.
- Returning responses to the frontend.

### 2.2 AI Backend – Python FastAPI

The AI Backend owns AI-related processing.

Responsibilities:

- PDF parsing and extraction.
- Document cleaning and preprocessing.
- Text chunking.
- Embedding generation.
- Vector storage and retrieval.
- Hybrid search and reranking.
- RAG-based answer generation.
- Evidence and citation extraction.
- Literature review generation.
- Knowledge graph generation.
- Research analysis and evaluation.

### 2.3 Communication Architecture

The frontend communicates exclusively with Java. Java communicates with Python through authenticated internal REST APIs.

```mermaid
flowchart TD
    A[Next.js Frontend]
    B[Java Spring Boot]
    C[Python FastAPI]
    D[(PostgreSQL)]
    E[(Redis)]
    F[MinIO Object Storage]
    G[AI Workers]

    A -->|REST / SSE| B
    B -->|Internal REST APIs| C

    B -->|Core Schema| D
    C -->|AI Schema| D

    B -->|Upload coordination| F
    C -->|Read PDF files| F

    C --> E
    E --> G
    G --> C

    C -->|Job events / callbacks| B
```

**Important rules:**

- The frontend must never call Python directly.
- Java is responsible for checking user permissions before invoking AI operations.
- Python must not directly modify Core-owned database tables.
- Java must not directly modify AI-owned database tables.
- Both services communicate through documented API contracts.

---

## 3. API Design Standards

### 3.1 Base URLs

| Service | Base URL | Access |
|---|---|---|
| Core Backend | `http://core:8080` | Frontend and internal |
| AI Backend | `http://ai:8000` | Internal only |

These are Docker Compose service names. Production deployment should use private service networking and HTTPS where appropriate.

### 3.2 API Versioning

All internal endpoints use versioned paths:

```text
/internal/v1/
```

Example:

```text
POST /internal/v1/ingestion/jobs
```

Breaking changes should introduce a new API version rather than silently changing existing request or response structures.

### 3.3 Standard Headers

Every internal request should include:

| Header | Purpose |
|---|---|
| `Authorization` | Service authentication |
| `Content-Type` | Request content type |
| `X-Request-ID` | Request correlation |
| `Idempotency-Key` | Prevent duplicate job creation where applicable |
| `X-API-Version` | Contract version |

Example:

```http
POST /internal/v1/ingestion/jobs HTTP/1.1
Host: ai:8000
Authorization: Bearer <service-token>
Content-Type: application/json
X-Request-ID: req-12345
Idempotency-Key: ingestion-file-uuid-v1
X-API-Version: 1
```

### 3.4 Common Data Conventions

- Primary identifiers: UUID.
- Timestamps: ISO 8601 UTC.
- Request and response bodies: JSON.
- Binary PDF files: Object storage, not JSON payloads.
- Long-running operations: Asynchronous job execution.
- Pagination: Cursor-based where large result collections are returned.

---

## 4. Service Authentication and Security

The Core and AI services must authenticate each other independently of user authentication.

### 4.1 Service-to-Service Authentication

For the initial implementation:

- Use a dedicated internal service token.
- Store tokens in environment variables or a secrets manager.
- Never expose the service token to the frontend.
- Validate the token on every internal request.
- Use separate credentials for each service.
- Use TLS in production.

Example:

```env
CORE_SERVICE_TOKEN=<secret>
AI_SERVICE_TOKEN=<secret>
```

The actual token exchange or validation mechanism must be configured consistently on both services. A production deployment can use mutual TLS or short-lived service credentials.

### 4.2 User Context

Java authenticates the user and verifies workspace permissions before sending an AI request.

Example context:

```json
{
  "user_id": "uuid",
  "workspace_id": "uuid",
  "conversation_id": "uuid"
}
```

This context is trusted only because the request comes from the authenticated Core service.

Python must not treat a user-provided ID from an untrusted frontend request as proof of authorization.

### 4.3 Authorization Rules

| Operation | Authorization owner |
|---|---|
| Upload a paper | Java |
| Access a workspace | Java |
| Read a conversation | Java |
| Ask a research question | Java |
| Retrieve document chunks | Python, using authorized scope |
| Generate embeddings | Python |
| Generate literature review | Java validates access; Python executes |
| Access generated results | Java |

Java must validate that the requested papers belong to the authorized workspace before starting processing or retrieval.

For workspace-wide retrieval, the AI service must apply a workspace-aware paper scope. The scope should be synchronized from Core or explicitly supplied in the query contract. Do not rely on an unrestricted vector search followed by filtering the returned answer.

---

## 5. PDF Ingestion APIs

The PDF ingestion workflow is responsible for processing uploaded research papers and making their content searchable.

### 5.1 Workflow

```mermaid
sequenceDiagram
    participant F as Frontend
    participant C as Java Core
    participant S as MinIO
    participant A as Python AI
    participant W as AI Worker
    participant DB as AI Database

    F->>C: Request upload
    C->>C: Validate user and workspace
    C->>S: Generate upload URL
    C-->>F: Upload URL and file ID
    F->>S: Upload PDF
    F->>C: Confirm upload
    C->>C: Create processing job
    C->>A: POST ingestion job
    A->>DB: Create AI job
    A-->>C: Return AI job ID
    A->>W: Queue processing
    W->>S: Read PDF
    W->>W: Parse, chunk and embed
    W->>DB: Store extracted data
    W-->>C: Send job event
    C->>C: Update core job status
    C-->>F: Updated processing status
```

### 5.2 Create Ingestion Job

**Endpoint**

```http
POST /internal/v1/ingestion/jobs
```

**Purpose**

Java requests Python to process an uploaded PDF.

**Request**

```json
{
  "core_job_id": "uuid",
  "paper_id": "uuid",
  "paper_file_id": "uuid",
  "workspace_id": "uuid",
  "uploaded_by": "uuid",
  "file": {
    "storage_provider": "MINIO",
    "bucket": "research-papers",
    "object_key": "papers/2026/paper-file-uuid.pdf",
    "mime_type": "application/pdf",
    "file_size_bytes": 2456789,
    "checksum_sha256": "sha256-checksum"
  },
  "processing_options": {
    "extract_metadata": true,
    "extract_tables": true,
    "extract_figures": true,
    "generate_embeddings": true
  },
  "callback_url": "http://core:8080/internal/v1/ai-jobs/events"
}
```

**Response – 202 Accepted**

```json
{
  "success": true,
  "data": {
    "ai_job_id": "uuid",
    "core_job_id": "uuid",
    "status": "QUEUED",
    "created_at": "2026-12-10T08:00:00Z"
  }
}
```

**Notes**

- `core_job_id` connects the Python job to the Java-owned processing job.
- `paper_file_id` identifies the exact PDF version.
- `object_key` identifies the file in MinIO.
- Python uses its own restricted storage credentials to read the PDF.
- Python must not modify Core database records.
- The ingestion request must be idempotent for the same file version and operation.
- The callback URL must be validated against an allowlist of internal Core service URLs.

### 5.3 Get Ingestion Job Status

**Endpoint**

```http
GET /internal/v1/ingestion/jobs/{ai_job_id}
```

**Response**

```json
{
  "success": true,
  "data": {
    "ai_job_id": "uuid",
    "core_job_id": "uuid",
    "status": "PROCESSING",
    "progress": 65,
    "current_stage": "GENERATING_EMBEDDINGS",
    "completed_stages": [
      "PDF_VALIDATION",
      "TEXT_EXTRACTION",
      "CHUNKING"
    ],
    "started_at": "2026-12-10T08:01:00Z",
    "completed_at": null,
    "error": null
  }
}
```

### 5.4 Ingestion Status Values

| Status | Meaning |
|---|---|
| `QUEUED` | Waiting for a worker |
| `PROCESSING` | Processing started |
| `COMPLETED` | Ingestion completed |
| `FAILED` | Processing failed |
| `CANCELLED` | Processing cancelled |

Detailed stages can include:

```text
PDF_VALIDATION
PDF_PARSING
TEXT_EXTRACTION
METADATA_EXTRACTION
CHUNKING
GENERATING_EMBEDDINGS
STORING_VECTORS
COMPLETED
```

Progress is informational. It should not be interpreted as a guarantee of exact remaining execution time.

---

## 6. RAG Query APIs

RAG APIs allow Java to request evidence-backed answers from the AI service.

### 6.1 Query Workflow

```mermaid
sequenceDiagram
    participant F as Frontend
    participant C as Java Core
    participant A as Python AI
    participant V as Vector Store
    participant L as LLM

    F->>C: Send question
    C->>C: Validate user and workspace
    C->>C: Save user message
    C->>A: POST query
    A->>A: Query preprocessing
    A->>V: Hybrid retrieval
    V-->>A: Relevant chunks
    A->>A: Reranking
    A->>L: Generate grounded answer
    L-->>A: Answer
    A->>A: Attach evidence citations
    A-->>C: Answer and citations
    C->>C: Save assistant message and citations
    C-->>F: Return answer
```

### 6.2 Execute RAG Query

**Endpoint**

```http
POST /internal/v1/queries
```

**Purpose**

Generate an answer using research papers accessible within the requested workspace scope.

**Request**

```json
{
  "request_id": "uuid",
  "user_id": "uuid",
  "workspace_id": "uuid",
  "conversation_id": "uuid",
  "core_message_id": "uuid",
  "query": {
    "text": "Compare the energy efficiency techniques used in these papers.",
    "language": "en"
  },
  "scope": {
    "type": "WORKSPACE",
    "paper_ids": [
      "paper-uuid-1",
      "paper-uuid-2"
    ]
  },
  "retrieval_options": {
    "top_k": 10,
    "use_hybrid_search": true,
    "use_reranking": true
  },
  "generation_options": {
    "temperature": 0.2,
    "max_tokens": 2000
  }
}
```

**Scope rules**

- `WORKSPACE`: Search all ready papers associated with the authorized workspace. Because `ai_schema` does not store `core_schema.workspace_papers` memberships, Java must resolve the authorized `paper_ids` for the workspace before calling Python and pass them explicitly in `scope.paper_ids`.
- `SELECTED_PAPERS`: Search only the explicitly supplied `paper_ids` (subset of workspace papers).
- `paper_ids` must be validated by Java against the workspace's authorized paper associations.
- Python must reject an empty `paper_ids` list (do not fall back to an unscoped search across all documents in `ai_schema`). If a workspace has no ready papers, Java should handle it before calling Python (e.g., prompt the user to upload or wait for ingestion).

**Response – 200 OK**

```json
{
  "success": true,
  "data": {
    "query_id": "uuid",
    "status": "COMPLETED",
    "answer": {
      "text": "The analyzed papers use several approaches to improve energy efficiency..."
    },
    "citations": [
      {
        "citation_number": 1,
        "paper_id": "uuid",
        "paper_file_id": "uuid",
        "source_chunk_id": "uuid",
        "paper_title": "Energy Efficient LLM Inference",
        "page_number": 5,
        "section": "Methodology",
        "evidence_text": "The proposed method reduces computational overhead..."
      }
    ],
    "retrieval_metadata": {
      "retrieved_chunks": 10,
      "reranked_chunks": 5
    },
    "model_metadata": {
      "provider": "configured-provider",
      "model": "configured-model"
    },
    "created_at": "2026-12-10T08:05:00Z"
  }
}
```

**Important**

- Python returns citations with stable `source_chunk_id` values.
- Java stores citation snapshots in `message_citations`.
- Java owns the final conversation and message records.
- Citation metadata must identify the exact paper file version and page.
- The AI service must not fabricate citations or source references.
- If evidence is insufficient, the answer must explicitly communicate that limitation.

### 6.3 Streaming RAG Query

For a better chat experience, the AI service may support token streaming.

**Endpoint**

```http
POST /internal/v1/queries/stream
```

**Response content type**

```http
Content-Type: text/event-stream
```

Example event stream:

```text
event: query_started
data: {"query_id":"uuid"}

event: token
data: {"text":"The"}

event: token
data: {"text":" research"}

event: token
data: {"text":" indicates..."}

event: citations
data: {"citations":[{"citation_number":1,"source_chunk_id":"uuid","page_number":5}]}

event: query_completed
data: {"query_id":"uuid","status":"COMPLETED"}
```

**Streaming rules**

- Java proxies the Python stream to the frontend.
- The frontend receives SSE from Java, not Python.
- Java saves the final assistant message after successful completion.
- Citations must be delivered with their corresponding source metadata.
- If streaming fails, Java must record the appropriate message/job failure state.
- The same request must not create duplicate assistant messages during retries.

For the MVP, implement non-streaming queries first and add streaming once the basic RAG pipeline is stable.

---

## 7. Literature Review APIs

Literature review generation is a longer-running AI operation and should execute asynchronously.

### 7.1 Create Literature Review Job

**Endpoint**

```http
POST /internal/v1/literature-reviews/jobs
```

**Request**

```json
{
  "core_job_id": "uuid",
  "review_id": "uuid",
  "workspace_id": "uuid",
  "user_id": "uuid",
  "title": "Energy Efficiency in Large Language Models",
  "paper_ids": [
    "paper-uuid-1",
    "paper-uuid-2",
    "paper-uuid-3"
  ],
  "options": {
    "extract_methodologies": true,
    "compare_findings": true,
    "identify_themes": true,
    "identify_contradictions": true,
    "identify_potential_research_gaps": true,
    "generate_citations": true
  },
  "output_format": "STRUCTURED"
}
```

**Response – 202 Accepted**

```json
{
  "success": true,
  "data": {
    "ai_job_id": "uuid",
    "core_job_id": "uuid",
    "review_id": "uuid",
    "status": "QUEUED"
  }
}
```

### 7.2 Get Literature Review Result

**Endpoint**

```http
GET /internal/v1/literature-reviews/{review_id}/result
```

**Response**

```json
{
  "success": true,
  "data": {
    "review_id": "uuid",
    "status": "COMPLETED",
    "sections": [
      {
        "section_id": "uuid",
        "title": "Introduction",
        "content": "This review examines..."
      },
      {
        "section_id": "uuid",
        "title": "Methodology Comparison",
        "content": "The analyzed papers employ..."
      },
      {
        "section_id": "uuid",
        "title": "Potential Research Gaps",
        "content": "Within the analyzed papers, limited attention is given to..."
      }
    ],
    "citations": [
      {
        "citation_number": 1,
        "paper_id": "uuid",
        "paper_file_id": "uuid",
        "source_chunk_id": "uuid",
        "page_number": 4,
        "evidence_text": "..."
      }
    ],
    "created_at": "2026-12-10T08:30:00Z"
  }
}
```

**Research integrity rules**

- Research gaps must be described as potential gaps in the analyzed literature.
- The system must not claim that a gap is novel without broader literature verification.
- Every factual claim must be linked to supporting evidence where possible.
- Human review is required before treating generated content as a final academic review.

---

## 8. AI Job Event Callback API

Python performs long-running operations using background workers. Java needs updates to maintain the application-level processing status.

### 8.1 Callback Endpoint

**Owned by Java**

```http
POST /internal/v1/ai-jobs/events
```

Python sends job lifecycle events to Java.

**Request**

```json
{
  "event_id": "uuid",
  "ai_job_id": "uuid",
  "core_job_id": "uuid",
  "event_type": "JOB_STAGE_COMPLETED",
  "status": "PROCESSING",
  "stage": "GENERATING_EMBEDDINGS",
  "progress": 75,
  "timestamp": "2026-12-10T08:10:00Z",
  "error": null
}
```

Example failure event:

```json
{
  "event_id": "uuid",
  "ai_job_id": "uuid",
  "core_job_id": "uuid",
  "event_type": "JOB_FAILED",
  "status": "FAILED",
  "stage": "PDF_PARSING",
  "progress": 20,
  "timestamp": "2026-12-10T08:12:00Z",
  "error": {
    "code": "PDF_PARSE_FAILED",
    "message": "Unable to extract text from the uploaded PDF.",
    "retryable": false
  }
}
```

**Response**

```json
{
  "success": true,
  "data": {
    "event_id": "uuid",
    "received": true
  }
}
```

### 8.2 Callback Rules

- Every event must have a unique `event_id`.
- Java must process each event idempotently.
- Python should retry failed callback deliveries.
- Java should reject duplicate events without duplicating state changes.
- Events should be stored in `job_events`.
- Python remains the source of truth for detailed AI processing stages.
- Java remains the source of truth for application-level job status.
- Java may poll Python's job-status endpoint as a fallback if callbacks are delayed or lost.

---

## 9. Common API Response Structure

All JSON APIs should follow a consistent response format.

### 9.1 Successful Response

```json
{
  "success": true,
  "data": {},
  "error": null,
  "request_id": "uuid"
}
```

### 9.2 Failed Response

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "DOCUMENT_NOT_FOUND",
    "message": "The requested document could not be found.",
    "details": {},
    "retryable": false
  },
  "request_id": "uuid",
  "timestamp": "2026-12-10T08:00:00Z"
}
```

### 9.3 HTTP Status Codes

| Status | Meaning |
|---|---|
| `200 OK` | Successful operation |
| `202 Accepted` | Asynchronous job accepted |
| `400 Bad Request` | Invalid request |
| `401 Unauthorized` | Invalid service credentials |
| `403 Forbidden` | Operation not permitted |
| `404 Not Found` | Resource not found |
| `409 Conflict` | Duplicate or conflicting operation |
| `413 Payload Too Large` | Request exceeds allowed size |
| `422 Unprocessable Entity` | Validation or processing input error |
| `429 Too Many Requests` | Rate limit exceeded |
| `500 Internal Server Error` | Unexpected service error |
| `502 Bad Gateway` | Upstream service failure |
| `503 Service Unavailable` | Service temporarily unavailable |
| `504 Gateway Timeout` | Upstream timeout |

---

## 10. Error Codes

Use stable application-level error codes instead of relying only on HTTP status codes.

| Error Code | Description | Retryable |
|---|---|---|
| `INVALID_REQUEST` | Invalid request structure | No |
| `UNAUTHORIZED_SERVICE` | Service authentication failed | No |
| `DOCUMENT_NOT_FOUND` | PDF or document not found | No |
| `UNSUPPORTED_FILE_TYPE` | Unsupported document format | No |
| `PDF_PARSE_FAILED` | PDF parsing failed | Usually no |
| `EMBEDDING_GENERATION_FAILED` | Embedding generation failed | Yes |
| `VECTOR_STORE_UNAVAILABLE` | Vector database unavailable | Yes |
| `RETRIEVAL_FAILED` | Document retrieval failed | Yes |
| `LLM_PROVIDER_UNAVAILABLE` | LLM provider unavailable | Yes |
| `INSUFFICIENT_EVIDENCE` | Insufficient supporting evidence | No |
| `JOB_ALREADY_EXISTS` | Duplicate job request | Depends |
| `JOB_NOT_FOUND` | AI job not found | No |
| `PROCESSING_TIMEOUT` | Processing exceeded timeout | Depends |
| `INTERNAL_AI_ERROR` | Unexpected AI service error | Depends |

Error messages must not expose credentials, internal stack traces, private object-storage paths, or sensitive user data.

---

## 11. Timeout, Retry and Idempotency Strategy

### 11.1 Timeout Strategy

Different operations need different timeout policies.

| Operation | Suggested timeout |
|---|---|
| Health check | 3 seconds |
| Create ingestion job | 5–10 seconds |
| Get job status | 5 seconds |
| Non-streaming RAG query | 60–120 seconds |
| Create literature review job | 5–10 seconds |
| Get review result | 10 seconds |

These are initial configuration values, not guaranteed execution limits. Tune them using measured latency.

Long-running work must be submitted as an asynchronous job rather than keeping an HTTP request open.

### 11.2 Retry Strategy

Use Resilience4j on the Java side for appropriate internal HTTP calls.

Recommended rules:

- Retry temporary connection failures.
- Retry `502`, `503`, and `504` where appropriate.
- Use exponential backoff with jitter.
- Do not retry invalid requests or authorization failures.
- Do not blindly retry expensive LLM operations.
- Use idempotency keys for job creation.
- Avoid retrying after a non-idempotent operation unless its outcome is known.

### 11.3 Idempotency

For ingestion and literature review job creation:

```http
Idempotency-Key: <unique-operation-key>
```

Python must return the existing job when the same key is received again for the same operation.

A different payload with an already-used key should return a conflict.

For RAG queries, use `request_id` and `core_message_id` to prevent duplicate processing and duplicate assistant messages.

---

## 12. Database Ownership and Data Exchange

The services share PostgreSQL infrastructure initially but own separate logical schemas.

| Data | Owner |
|---|---|
| Users and authentication | Java |
| Workspaces and members | Java |
| Papers and PDF metadata | Java |
| Conversations and messages | Java |
| Core processing jobs | Java |
| Detailed AI processing jobs | Python |
| Extracted document text | Python |
| Document pages and chunks | Python |
| Embeddings and vector indexes | Python |
| Retrieval results | Python |
| Knowledge graph | Python |
| Research analysis results | Python |

### Cross-Service Identifiers

The following identifiers may be exchanged through APIs:

```text
user_id
workspace_id
paper_id
paper_file_id
conversation_id
core_message_id
core_job_id
ai_job_id
source_chunk_id
review_id
```

Cross-service UUID references are API-level relationships, not direct foreign keys between service-owned schemas.

### Citation Storage

Python returns evidence references. Java stores the citation snapshot.

A citation should retain:

- Paper ID.
- Exact PDF file version ID.
- AI source chunk ID.
- Page number.
- Section name, where available.
- Evidence text snapshot.
- Citation number.

This ensures citations remain understandable even if the AI service reprocesses a document or changes its chunking strategy.

---

## 13. Health and Readiness APIs

Python should expose health endpoints for infrastructure monitoring.

### Liveness

```http
GET /health
```

Response:

```json
{
  "status": "UP"
}
```

### Readiness

```http
GET /ready
```

Response:

```json
{
  "status": "READY",
  "dependencies": {
    "database": "UP",
    "redis": "UP",
    "object_storage": "UP"
  }
}
```

Liveness checks whether the service process is alive. Readiness checks whether it can accept work.

Health endpoints should not reveal credentials or sensitive infrastructure configuration.

---

## 14. Initial API Endpoint Summary

| Owner | Method | Endpoint | Purpose |
|---|---|---|---|
| Python AI | `GET` | `/health` | Liveness check |
| Python AI | `GET` | `/ready` | Readiness check |
| Python AI | `POST` | `/internal/v1/ingestion/jobs` | Create PDF ingestion job |
| Python AI | `GET` | `/internal/v1/ingestion/jobs/{id}` | Get ingestion status |
| Python AI | `POST` | `/internal/v1/queries` | Execute RAG query |
| Python AI | `POST` | `/internal/v1/queries/stream` | Stream RAG response |
| Python AI | `POST` | `/internal/v1/literature-reviews/jobs` | Create review job |
| Python AI | `GET` | `/internal/v1/literature-reviews/{id}/result` | Get review result |
| Python AI | `GET` | `/internal/v1/jobs/{id}` | Generic AI job status, if implemented |
| Java Core | `POST` | `/internal/v1/ai-jobs/events` | Callback endpoint on Core (`core:8080`) called by Python workers |

The generic job-status endpoint is optional if the ingestion and review-specific status endpoints provide everything required.

---

## 15. Implementation Order

Implement the API contracts incrementally rather than building every feature simultaneously.

| Phase | Implementation | Priority |
|---|---|---|
| 1 | Service authentication and health checks | High |
| 2 | Ingestion job creation and status | High |
| 3 | PDF parsing, chunking and embedding integration | High |
| 4 | Basic RAG query endpoint | High |
| 5 | Citation response and persistence | High |
| 6 | Job event callbacks | High |
| 7 | Streaming RAG | Medium |
| 8 | Literature review generation | Medium |
| 9 | Advanced research analysis and graph APIs | Later |

### Suggested First Milestone

The first working end-to-end milestone should be:

1. User creates a workspace.
2. User uploads a research paper.
3. Java stores the paper metadata and PDF file reference.
4. Java creates an ingestion job in Python.
5. Python extracts text, creates chunks and generates embeddings.
6. Python reports completion to Java.
7. User asks a question about the uploaded paper.
8. Java sends the query to Python.
9. Python retrieves relevant chunks and generates an answer with citations.
10. Java stores and returns the answer.

Once this flow works reliably, expand to multi-paper comparison and literature review generation.

---

## 16. Design Principles

The following principles should remain consistent throughout development:

1. **Clear ownership:** Each backend owns its business domain and database schema.
2. **No direct database coupling:** Services exchange data through documented APIs.
3. **Secure communication:** Internal APIs require service authentication.
4. **Asynchronous processing:** Expensive operations run in background workers.
5. **Evidence-backed responses:** Research answers must be traceable to source passages.
6. **Idempotency:** Retried requests must not create duplicate jobs or messages.
7. **Versioned contracts:** Breaking API changes require explicit versioning.
8. **Observability:** Requests and jobs must be traceable across both services.
9. **Modularity:** The AI service should hide vector-store and LLM-provider implementation details behind interfaces.
10. **Incremental implementation:** Start with PDF ingestion and basic RAG before introducing advanced AI capabilities.

---

**Document Status:** Proposed API contract for ResearchMate.

**Next Step:** Review and finalize the request/response structures before implementing the corresponding Spring Boot clients and FastAPI endpoints.