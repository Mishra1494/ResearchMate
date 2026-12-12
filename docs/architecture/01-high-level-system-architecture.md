# ResearchMate – High-Level System Architecture

**Project:** ResearchMate – AI Research Paper Assistant  
**Architecture Style:** Monorepo with independently deployable services  
**Version:** 1.0  
**Status:** Initial Architecture Design

---

## 1. Overview

ResearchMate is an AI-powered research paper assistant designed to help researchers analyze, understand, compare, and explore academic research papers using Retrieval-Augmented Generation (RAG).

The system allows users to upload multiple research papers, ask questions across documents, compare research methodologies, identify potential research gaps, and generate evidence-backed literature reviews.

The application uses three primary application layers:

1. **Frontend:** Next.js and TypeScript.
2. **Backend Core:** Java and Spring Boot.
3. **Backend AI:** Python and FastAPI.

The architecture follows a service-oriented approach within a monorepo. Each application maintains independent responsibilities, dependencies, and deployment configurations.

## 2. Architectural Goals

The architecture is designed around the following goals:

- Separation of business logic and AI processing.
- Independent development and deployment of services.
- Scalable document ingestion and retrieval.
- Reliable and traceable AI-generated responses.
- Secure document and workspace management.
- Extensible RAG architecture.
- Maintainable and testable application modules.

## 3. High-Level Architecture Diagram

```mermaid
flowchart TB
    U[Researcher]

    subgraph Presentation["Presentation Layer"]
        FE["Frontend - Next.js + TypeScript"]
        UI["Dashboard | Paper Management | AI Chat | Reports"]
        FE --- UI
    end

    subgraph Application["Application Backend - Java"]
        API["Spring Boot REST API"]
        AUTH["Authentication & Authorization"]
        WS["Workspace Management"]
        PM["Paper Management"]
        CHAT["Conversation Management"]
        ORCH["AI Service Orchestration"]

        API --> AUTH
        API --> WS
        API --> PM
        API --> CHAT
        API --> ORCH
    end

    subgraph Intelligence["AI Backend - Python"]
        AIAPI["FastAPI"]
        ING["Document Ingestion"]
        PARSE["PDF Parsing & Chunking"]
        EMB["Embedding Generation"]
        RET["Hybrid Retrieval"]
        RERANK["Reranking"]
        GEN["LLM Generation"]
        GRAPH["Knowledge Graph / Graph RAG"]
        EVAL["RAG Evaluation"]

        AIAPI --> ING
        ING --> PARSE
        PARSE --> EMB
        AIAPI --> RET
        RET --> RERANK
        RERANK --> GEN
        AIAPI --> GRAPH
        AIAPI --> EVAL
    end

    subgraph Infrastructure["Infrastructure Layer"]
        DB[("PostgreSQL + pgvector")]
        REDIS[("Redis")]
        STORAGE[("Object Storage")]
        LLM["External LLM / Embedding APIs"]
    end

    U --> FE
    FE <-->|HTTPS / REST / SSE| API
    ORCH <-->|Internal REST API| AIAPI

    PM --> DB
    CHAT --> DB
    WS --> DB
    ING --> STORAGE
    ING --> DB
    EMB --> DB
    RET --> DB
    GRAPH --> DB
    GEN <--> LLM
    EMB <--> LLM
    ORCH --> REDIS
    ING --> REDIS
```

**Diagram explanation:**

- The frontend communicates with the Java backend through REST APIs and Server-Sent Events.
- Java acts as the primary application backend.
- Python provides independent AI and RAG capabilities.
- Java communicates with Python through internal APIs.
- PostgreSQL stores application metadata and vector representations.
- Redis supports caching and job coordination.
- Object storage maintains original research documents.
- External LLM and embedding providers support AI processing.

## 4. Architectural Components

### 4.1 Frontend – Next.js

**Technology:** Next.js, React, TypeScript, Tailwind CSS.

Responsibilities:

- User registration and login interfaces.
- Research workspace dashboard.
- Research paper upload and management.
- PDF viewing.
- AI-powered research chat.
- Research paper comparison.
- Literature review interface.
- Knowledge graph visualization.

The frontend communicates with the Java backend and does not directly access internal AI services.

### 4.2 Backend Core – Java

**Technology:** Java, Spring Boot, Spring Security, Spring Data JPA.

The Java backend acts as the primary application service and manages business operations.

Responsibilities:

- Authentication and authorization.
- User and workspace management.
- Role-based access control.
- Research paper metadata management.
- Conversation and chat history management.
- Subscription and usage management.
- Upload coordination.
- AI service orchestration.
- API validation and error handling.

The Java backend is responsible for enforcing application-level permissions before allowing AI operations.

### 4.3 Backend AI – Python

**Technology:** Python, FastAPI, LangChain, LangGraph.

The Python backend handles all AI-related operations.

Responsibilities:

**Document Processing**
- PDF parsing.
- Text extraction.
- Document structure identification.
- Semantic chunking.
- Metadata extraction.

**Embedding Generation**
- Generate vector embeddings.
- Maintain document and chunk relationships.
- Store embeddings in PostgreSQL with pgvector.

**Retrieval**
- Semantic vector search.
- BM25 keyword search.
- Hybrid retrieval.
- Metadata filtering.
- Query transformation.

**Reranking**
- Cross-encoder reranking.
- Relevance scoring.
- Context selection.

**Generation**
- Context-aware answer generation.
- Source attribution.
- Citation generation.
- Structured research summaries.

**Research Intelligence**
- Paper comparison.
- Methodology extraction.
- Knowledge graph construction.
- Graph-based retrieval.
- Research gap exploration.
- Literature review generation.

**Evaluation**
- Retrieval quality evaluation.
- Answer faithfulness.
- Context relevance.
- Response quality measurement.

### 4.4 Database – PostgreSQL + pgvector

PostgreSQL serves as the primary relational database.

It stores:

- User information.
- Workspace information.
- Research paper metadata.
- Conversations and messages.
- Document chunks.
- Vector embeddings.
- Knowledge graph entities and relationships.

The database will use separate schemas to maintain ownership boundaries between the Java and Python services.

### 4.5 Redis

Redis provides:

- Frequently accessed data caching.
- Temporary processing state.
- Job coordination.
- Rate limiting support.
- Short-lived application data.

### 4.6 Object Storage

Object storage maintains original uploaded PDF documents.

It provides:

- Document storage.
- Document retrieval.
- Scalable file management.
- Separation of binary files from relational metadata.

An S3-compatible storage solution such as MinIO can be used during development.

### 4.7 External AI Providers

The Python service communicates with external AI providers for:

- Large Language Model inference.
- Embedding generation.
- Optional specialized model operations.

The architecture should support interchangeable providers through abstraction layers.

---

## 5. Service Communication

The system uses the following communication mechanisms:

| Communication | Protocol |
|---|---|
| Frontend → Java | HTTPS / REST |
| Frontend → Java streaming | SSE |
| Java → Python | Internal REST API |
| Java → PostgreSQL | JDBC / JPA |
| Python → PostgreSQL | SQLAlchemy |
| Services → Redis | Redis protocol |
| Services → Object Storage | S3-compatible API |
| Python → LLM providers | HTTPS APIs |

Internal service communication must use authenticated service-to-service requests.

The frontend must never receive direct access to internal Python service credentials or unrestricted database operations.

## 6. Major System Workflows

The architecture supports the following major workflows:

1. User authentication and workspace creation.
2. Research paper upload and document ingestion.
3. AI-powered question answering across multiple papers.
4. Hybrid retrieval and reranking.
5. Research paper comparison.
6. Research methodology and finding extraction.
7. Knowledge graph generation.
8. Evidence-backed literature review generation.

Detailed workflow diagrams will be maintained in separate architecture documents.

## 7. Security Considerations

- Session/JWT-based authentication using HTTP-only secure cookies for browser clients (with CSRF protection).
- Role-based authorization.
- Workspace-level document access control.
- Secure file upload validation.
- Internal API authentication.
- API rate limiting.
- Secure environment variable management.
- Validation of uploaded documents.
- Protection against unauthorized document retrieval.

Document permissions must be enforced during retrieval, not merely in the frontend.

## 8. Scalability and Reliability

The architecture is designed to evolve as application usage increases.

Potential improvements include:

- Independent scaling of Java and Python services.
- Asynchronous document processing.
- Dedicated ingestion workers.
- Message broker integration.
- Redis-based caching.
- Database indexing and query optimization.
- Background task monitoring.
- Centralized logging and observability.

Technologies such as Kafka, RabbitMQ and Kubernetes can be introduced when workload requirements justify them.

## 9. Deployment Architecture

During initial development, all services will run locally using Docker Compose where practical.

The deployment environment will contain:

- Next.js frontend.
- Java Spring Boot application.
- Python FastAPI application.
- PostgreSQL with pgvector.
- Redis.
- S3-compatible object storage.

Each application will have an independent build and deployment process.

## 10. Repository Structure

```text
ResearchMate/
│
├── frontend/
│
├── backend/
│   ├── core/                 # Java Spring Boot
│   └── ai/                   # Python FastAPI
│
├── infrastructure/
│   ├── docker/
│   ├── database/
│   └── storage/
│
├── docs/
│   ├── architecture/
│   ├── api-contracts/
│   └── database-design/
│
├── scripts/
│
├── docker-compose.yml
├── .env.example
└── README.md
```

## 11. Future Architectural Evolution

The initial implementation will maintain a modular Java backend and an independent Python AI service.

As the product grows, the architecture may evolve to include:

- Dedicated document ingestion services.
- Distributed background processing.
- Specialized AI services.
- Dedicated graph database infrastructure.
- Advanced observability.
- Container orchestration.
- Multi-region deployment.

These components will be introduced based on actual technical requirements rather than unnecessary early complexity.

## 12. Conclusion

ResearchMate adopts a service-oriented architecture that separates presentation, application business logic, and AI intelligence.

Next.js provides the user interface, Java Spring Boot manages core application operations, and Python FastAPI handles document intelligence and advanced RAG workflows.

PostgreSQL, pgvector, Redis and object storage provide the supporting infrastructure.

This architecture provides a maintainable foundation for developing ResearchMate as a scalable AI-powered research assistant while keeping the system flexible enough for future expansion.

---

**Document Status:** Initial Architecture Design  
**Project:** ResearchMate  
**Architecture Version:** 1.0