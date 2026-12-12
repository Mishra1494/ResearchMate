# ResearchMate – Service Communication Architecture

**Document:** Service Communication Architecture  
**Version:** 1.0  
**Project:** ResearchMate – AI Research Paper Assistant  
**Architecture:** Next.js + Spring Boot + Python FastAPI + PostgreSQL/pgvector + Redis

---

## 1. Overview

ResearchMate follows a modular architecture consisting of independently deployable frontend, backend and AI services.

Each service has a clearly defined responsibility and communicates with other services through controlled interfaces.

The primary services are:

1. **Frontend Service:** Next.js application responsible for user interaction.
2. **Core Backend Service:** Java Spring Boot application responsible for business logic and application management.
3. **AI Service:** Python FastAPI application responsible for document processing, RAG and AI workflows.
4. **Database Layer:** PostgreSQL with pgvector for persistent application and AI data.
5. **Cache and Job Coordination:** Redis for caching and background job coordination.
6. **Object Storage:** MinIO initially, for storing uploaded PDFs and generated documents.

The architecture uses synchronous REST APIs for request-response communication and asynchronous background processing for long-running operations.

### Architectural goals

- Clear separation of responsibilities.
- Independent service deployment.
- Secure internal communication.
- Minimal coupling between Java and Python.
- Reliable background processing.
- Consistent data ownership.
- Scalable AI processing.
- Easy debugging and monitoring.

---

## 2. High-Level Service Communication Diagram

```mermaid
flowchart TD
    U["User"] --> FE["Next.js Frontend"]

    FE -->|"HTTPS REST / SSE"| CORE["Spring Boot Core Backend"]

    CORE -->|"Internal REST API"| AI["Python FastAPI AI Service"]

    CORE --> DB[("PostgreSQL")]
    AI --> DB

    CORE --> REDIS[("Redis")]
    AI --> REDIS

    FE -->|"Presigned Upload URL"| STORAGE[("MinIO / Object Storage")]

    AI -->|"Read Original PDF"| STORAGE

    AI --> EMB["Embedding Model"]
    AI --> LLM["LLM Provider"]

    AI --> WORKER["Background Workers"]

    WORKER --> DB
    WORKER --> REDIS
    WORKER --> STORAGE
```

The diagram represents logical communication paths. Actual credentials, database schemas and network access should be configured according to service ownership.

---

## 3. Service Responsibilities

### 3.1 Next.js Frontend

The frontend is responsible for user interaction.

Main responsibilities:

- User registration and login interfaces.
- Workspace management.
- PDF upload interface.
- Paper management.
- AI chat interface.
- Literature review interface.
- Research comparison dashboards.
- Displaying citations and evidence.
- Streaming AI responses.

Communication:

- Sends user-facing HTTP requests to Spring Boot.
- Receives responses from Spring Boot.
- Uses SSE for streaming responses.
- Uploads PDFs directly to object storage using short-lived presigned URLs.

The frontend must not directly communicate with internal Python APIs or access database credentials.

### 3.2 Spring Boot Core Backend

Spring Boot is the main application backend and entry point for user-facing business operations.

Main responsibilities:

- Authentication and authorization.
- User management.
- Workspace management.
- Paper metadata management.
- Conversation management.
- Subscription and usage management.
- Upload coordination.
- Literature review management.
- AI request orchestration.
- API validation.
- Access control.

Communication:

- Receives requests from Next.js.
- Communicates with Python through internal REST APIs.
- Manages application-owned PostgreSQL tables.
- Coordinates background processing.
- Provides SSE streams to the frontend.

Spring Boot acts as the trusted application boundary between users and internal AI processing.

### 3.3 Python FastAPI AI Service

Python handles the AI and research processing functionality.

Main responsibilities:

- PDF parsing and extraction.
- Document chunking.
- Embedding generation.
- Vector retrieval.
- BM25 retrieval.
- Hybrid search.
- Reranking.
- LLM answer generation.
- Citation mapping.
- Research paper analysis.
- Research gap identification.
- Literature review generation.
- RAG evaluation.

Communication:

- Receives internal requests from Spring Boot.
- Reads and processes documents from object storage.
- Reads and writes AI-owned data.
- Communicates with embedding and LLM providers.
- Uses background workers for long-running processing.

Python should expose controlled internal APIs rather than becoming a second public application backend.

### 3.4 PostgreSQL and pgvector

PostgreSQL is the primary persistent database.

It stores:

- Users.
- Workspaces.
- Paper metadata.
- Conversations.
- Messages.
- Document chunks.
- Embeddings.
- Literature reviews.
- Citation metadata.
- Processing job records.

pgvector enables vector similarity search over document embeddings.

**Data ownership rule:**

- Spring Boot owns application and business data.
- Python owns AI processing data, such as chunks, embeddings and AI-specific analysis.
- Shared database access does not mean unrestricted table ownership.

Each service should access only the tables and schemas it is authorized to manage.

### 3.5 Redis

Redis supports temporary and coordination-related operations.

Potential use cases:

- Frequently accessed data caching.
- Retrieval result caching.
- Rate limiting.
- Background job queues.
- Job coordination.
- Temporary processing state.

Redis is not the permanent source of truth for users, papers or conversations.

### 3.6 Object Storage

Object storage stores large files outside PostgreSQL.

Examples:

- Original research PDFs.
- Generated literature review PDFs.
- Exported DOCX documents.
- Other uploaded research documents.

MinIO can be used during local development and initial deployment. A compatible cloud object storage service can be introduced later.

---

## 4. Communication Patterns

ResearchMate uses two primary communication patterns.

### A. Synchronous Communication

Synchronous communication means the calling service waits for a response.

Example:

```text
Next.js
   |
   | HTTP Request
   v
Spring Boot
   |
   | Internal REST Request
   v
Python FastAPI
   |
   | Response
   v
Spring Boot
   |
   | HTTP Response
   v
Next.js
```

Suitable use cases:

- User authentication.
- Workspace retrieval.
- Paper metadata retrieval.
- Upload initialization.
- Submitting a RAG query.
- Retrieving conversation history.
- Checking job status.

### B. Asynchronous Communication

Asynchronous processing is used when a task takes significant time.

Examples:

- PDF parsing.
- Embedding generation.
- Large-scale document ingestion.
- Literature review generation.
- Research paper analysis.
- Bulk document processing.

Example:

```text
Spring Boot
    |
    | Submit Processing Request
    v
Python FastAPI
    |
    | Queue Job
    v
Background Worker
    |
    | Process Document
    v
PostgreSQL / pgvector
    |
    | Update Job Status
    v
Spring Boot
    |
    | Notify Frontend
    v
Next.js
```

The API should acknowledge that the job was accepted without waiting for the entire processing pipeline to finish.

For the initial implementation, Python can use a background worker with Redis-backed job coordination. A message broker can be introduced when workload and reliability requirements justify it.

---

## 5. Frontend to Spring Boot Communication

All user-facing application requests should go through Spring Boot.

### Example API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register` | Register user |
| POST | `/api/v1/auth/login` | Authenticate user |
| GET | `/api/v1/workspaces` | Get workspaces |
| POST | `/api/v1/workspaces` | Create workspace |
| GET | `/api/v1/workspaces/{workspace_id}/papers` | Get workspace papers |
| POST | `/api/v1/workspaces/{workspace_id}/papers` | Create paper & initialize PDF upload |
| POST | `/api/v1/papers/{paper_id}/files/{paper_file_id}/complete-upload` | Confirm upload |
| POST | `/api/v1/conversations/{conversation_id}/messages` | Submit AI query |
| POST | `/api/v1/workspaces/{workspace_id}/literature-reviews` | Create literature review |

### Authentication

Browser clients authenticate via HTTP-only, `Secure` session/refresh cookies managed by Spring Boot (with `SameSite` policy and CSRF protection for state-changing requests).

The frontend never stores refresh tokens in `localStorage` and never receives internal service credentials.

Spring Boot validates the session cookie and checks the user's permissions before executing the requested operation.

---

## 6. Spring Boot to Python Communication

Spring Boot communicates with Python through private internal REST APIs.

This keeps the Java application independent of Python implementation details.

### Example internal endpoints

| Owner | Method | Endpoint | Purpose |
|---|---|---|---|
| Python AI | POST | `/internal/v1/ingestion/jobs` | Start PDF ingestion |
| Python AI | GET | `/internal/v1/ingestion/jobs/{ai_job_id}` | Get ingestion status |
| Python AI | POST | `/internal/v1/queries` | Execute RAG query |
| Python AI | POST | `/internal/v1/queries/stream` | Stream RAG query response |
| Python AI | POST | `/internal/v1/literature-reviews/jobs` | Start literature review |
| Python AI | GET | `/internal/v1/literature-reviews/{review_id}/result` | Get review result |
| Java Core | POST | `/internal/v1/ai-jobs/events` | Receive job event callbacks from Python |

### Example communication flow

A user asks a research question.

1. Next.js sends the question to Spring Boot.
2. Spring Boot validates the user and workspace.
3. Spring Boot prepares an internal AI request.
4. Python executes the RAG pipeline.
5. Python returns the generated answer and citation metadata.
6. Spring Boot stores the conversation.
7. Spring Boot returns the response to Next.js.

### Example internal request

```json
{
  "request_id": "req-123",
  "user_id": "user-001",
  "workspace_id": "workspace-456",
  "conversation_id": "conv-789",
  "core_message_id": "msg-002",
  "query": {
    "text": "What are the major limitations of existing approaches?",
    "language": "en"
  },
  "scope": {
    "type": "SELECTED_PAPERS",
    "paper_ids": [
      "paper-101",
      "paper-102"
    ]
  }
}
```

### Internal authentication

Internal APIs must not be publicly accessible.

Possible security mechanisms:

- Private network communication.
- Service-to-service authentication.
- Short-lived service tokens.
- API key authentication for initial development.
- Mutual TLS when stronger service identity is required.

The internal authentication mechanism should be configured independently of user authentication.

Python should validate the caller and request scope rather than blindly trusting workspace and paper IDs supplied in a request.

---

## 7. Database Communication and Ownership

ResearchMate uses one PostgreSQL database initially, with logically separated schemas.

Suggested structure:

```text
researchmate_db
│
├── core_schema
│   ├── users
│   ├── workspaces
│   ├── workspace_members
│   ├── papers
│   ├── conversations
│   ├── messages
│   ├── literature_reviews
│   └── subscriptions
│
└── ai_schema
    ├── document_chunks
    ├── embeddings
    ├── paper_analysis
    ├── research_themes
    ├── research_gaps
    └── ai_processing_jobs
```

### Ownership rules

| Data | Owner |
|---|---|
| Users and authentication | Spring Boot |
| Workspaces and memberships | Spring Boot |
| Paper metadata | Spring Boot |
| Conversations and messages | Spring Boot |
| Document chunks | Python |
| Embeddings | Python |
| Paper analysis | Python |
| Research themes and gaps | Python |
| Literature review management metadata | Spring Boot |
| AI-generated analysis artifacts | Python |

Both services may need to read certain records, but only the owning service should modify them.

For example:

- Python may read paper metadata to process a document.
- Spring Boot may read AI processing status to display it to users.
- Python should not directly modify user accounts.
- Spring Boot should not directly manipulate embedding vectors.

For the initial implementation, use separate database credentials and restrict permissions by schema wherever practical.

---

## 8. File Upload Communication

PDF uploads use direct object storage communication.

### Upload flow

```mermaid id="upl234"
sequenceDiagram
    participant U as User
    participant FE as Next.js
    participant BE as Spring Boot
    participant S as Object Storage
    participant AI as Python FastAPI
    participant W as Worker

    U->>FE: Select PDF
    FE->>BE: Request upload initialization
    BE->>BE: Validate user and workspace
    BE->>S: Generate presigned upload URL
    BE-->>FE: Return paper ID and upload URL
    FE->>S: Upload PDF directly
    S-->>FE: Upload successful
    FE->>BE: Confirm upload
    BE->>AI: Create ingestion job
    AI-->>BE: Job accepted
    BE-->>FE: Processing started
    AI->>W: Queue ingestion task
    W->>S: Read original PDF
    W->>AI: Process document
    W->>BE: Notify completion through authenticated callback
```

The callback shown is an optional notification mechanism. Another option is for Spring Boot to poll the Python job status endpoint.

The object storage URL should be short-lived and scoped to the specific upload.

---

## 9. AI Query Communication and Streaming

RAG queries may take longer than normal API requests.

ResearchMate can use Server-Sent Events (SSE) to progressively deliver responses.

### Proposed flow

```mermaid id="sse234"
sequenceDiagram
    participant U as User
    participant FE as Next.js
    participant BE as Spring Boot
    participant AI as Python FastAPI
    participant LLM as LLM Provider

    U->>FE: Ask question
    FE->>BE: POST /api/v1/conversations/{conversation_id}/messages
    BE->>BE: Validate access
    BE->>AI: POST /internal/v1/queries/stream
    AI->>AI: Retrieve relevant chunks
    AI->>LLM: Generate answer
    LLM-->>AI: Stream generated tokens
    AI-->>BE: Stream response events
    BE-->>FE: SSE events
    FE-->>U: Display answer progressively
    BE->>BE: Persist completed response
```

This diagram describes the intended streaming design.

Implementation considerations:

- Spring Boot should own the public SSE connection.
- Python should expose a controlled streaming response or another internal streaming mechanism.
- Spring Boot should forward events to the frontend.
- Persist the final answer and citation metadata.
- Handle disconnects and cancellation.
- Do not assume that a partially streamed answer is a completed response.

For the MVP, a normal synchronous JSON response can be implemented first, followed by SSE streaming.

---

## 10. Error Handling and Reliability

Communication failures should be handled at service boundaries.

### Common failure scenarios

| Scenario | Handling Strategy |
|---|---|
| Python service unavailable | Return controlled service error |
| Database unavailable | Fail request safely |
| Redis unavailable | Use configured fallback where possible |
| LLM provider unavailable | Retry according to policy |
| Object storage unavailable | Retry upload or processing |
| Internal request timeout | Apply timeout and controlled retry |
| Worker interruption | Resume from saved job state |
| Duplicate job submission | Use idempotency keys |
| Invalid internal request | Reject with validation error |

### Timeout management

Different operations require different timeout policies.

For example:

- Authentication: short timeout.
- Metadata retrieval: short timeout.
- RAG query: longer timeout.
- Literature review creation: return quickly after job acceptance.
- PDF ingestion: process asynchronously.

Avoid allowing a long-running AI operation to block application threads unnecessarily.

### Retry strategy

Retries should be limited and use exponential backoff where appropriate.

Do not blindly retry non-idempotent operations.

Use unique request IDs and idempotency keys to prevent duplicate processing.

---

## 11. Security Architecture

### User-facing security

- HTTPS for all public communication.
- JWT or another secure authentication mechanism.
- Role-based and workspace-level authorization.
- Input validation.
- Rate limiting.
- Usage quota enforcement.

### Internal service security

- Keep Python APIs on a private network.
- Authenticate service-to-service requests.
- Validate internal request payloads.
- Restrict database credentials.
- Protect object storage access.
- Never expose provider API keys to the frontend.

### Data security

- Enforce workspace isolation.
- Protect uploaded research documents.
- Avoid unnecessary document-content logging.
- Apply appropriate retention and deletion policies.
- Keep secrets outside source control.
- Treat extracted PDF content as untrusted input.

---

## 12. Observability and Monitoring

As ResearchMate grows, debugging across multiple services becomes important.

Each request should carry a correlation ID.

Example:

```text
Request ID: req-123

Next.js
   |
   v
Spring Boot
   |
   v
Python FastAPI
   |
   v
Retrieval Pipeline
   |
   v
LLM Provider
```

The same request ID should be included in relevant logs across services.

### Recommended monitoring

| Area | Metrics |
|---|---|
| Spring Boot | API latency, error rate, active requests |
| Python FastAPI | Processing latency, failed AI requests |
| Background Workers | Queue size, processing time, failed jobs |
| PostgreSQL | Query latency, connection usage |
| Redis | Memory usage, cache hit rate |
| Object Storage | Upload failures, storage usage |
| RAG Pipeline | Retrieval latency, reranking latency |
| LLM | Token usage, generation latency, provider errors |

Potential tools for future monitoring:

- Prometheus.
- Grafana.
- OpenTelemetry.
- Structured JSON logging.

---

## 13. Deployment Considerations

Each application should be independently deployable.

Suggested deployment structure:

```text
ResearchMate Deployment
│
├── frontend
│   └── Next.js
│
├── backend
│   ├── core
│   │   └── Spring Boot
│   │
│   └── ai
│       ├── FastAPI
│       └── Background Worker
│
├── infrastructure
│   ├── PostgreSQL + pgvector
│   ├── Redis
│   └── MinIO
│
└── external services
    ├── Embedding Provider
    └── LLM Provider
```

For local development, Docker Compose can start the infrastructure and services together.

For the initial release, avoid introducing Kubernetes, Kafka or multiple databases without a concrete need.

Scale the AI API and background workers independently when processing demand increases.

---

## 14. Future Architecture Evolution

The initial architecture uses REST communication and Redis-backed background processing.

As the application grows, the following improvements may be introduced:

### A. Message Broker

Introduce RabbitMQ or Kafka if reliable event-driven communication, workload buffering or higher processing throughput becomes necessary.

### B. API Gateway

Introduce an API gateway if multiple public backend services require centralized routing, rate limiting and security policies.

### C. Distributed Tracing

Use OpenTelemetry to trace requests across Next.js, Spring Boot and Python.

### D. Independent AI Workers

Scale ingestion, embedding generation, retrieval and literature review workers separately when their resource requirements differ.

### E. Database Separation

Move AI workloads into a separate database when storage, indexing or resource isolation requirements justify it.

These are future options, not mandatory MVP requirements.

---

## 15. Conclusion

The Service Communication Architecture defines how ResearchMate's frontend, core backend, AI service and infrastructure components interact.

Next.js provides the user interface, Spring Boot manages application logic and security, and Python FastAPI executes research and AI workflows.

REST APIs provide controlled synchronous communication, while background workers handle expensive document processing and literature review generation.

PostgreSQL, pgvector, Redis and object storage provide the infrastructure required to support these workflows.

**Core principle:** Every service should have a clearly defined responsibility, communicate through controlled interfaces and own the data it is responsible for managing.