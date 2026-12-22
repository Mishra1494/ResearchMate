# ResearchMate Documentation

Welcome to the official technical documentation for **ResearchMate – AI Research Paper Assistant**.

This directory contains the system architecture, workflows, service communication standards, API contracts, and database design documentation required to understand and develop the ResearchMate platform.

## 1. Documentation Structure

```text
docs/
├── README.md
│
├── architecture/
│   ├── 01-high-level-system-architecture.md
│   ├── 02-pdf-upload-workflow.md
│   ├── 03-rag-query-workflow.md
│   ├── 04-literature-review-workflow.md
│   └── 05-service-communication.md
│
├── api-contracts/
│   ├── 01-core-ai-service-api.md
│   ├── 02-frontend-core-api.md
│   └── 03-api-error-handling.md
│
├── database-design/
│   ├── 01-core-database-design.md
│   ├── 02-ai-database-design.md
│   └── 03-entity-relationship-diagram.md
│
└── implementation/
    ├── 06-database-foundation.md
    ├── 07-core-database-schema.md
    ├── 08-ai-database-implementation.md
    └── 10-rag-query-pipeline.md
```

## 2. Architecture Documentation

The architecture directory explains the overall system design and the interaction between its components.

| Document | Description |
|---|---|
| `01-high-level-system-architecture.md` | Overall system architecture, components, responsibilities, technology stack, and deployment approach. |
| `02-pdf-upload-workflow.md` | Complete PDF upload and ingestion process, including parsing, chunking, embeddings, and storage. |
| `03-rag-query-workflow.md` | End-to-end RAG pipeline, including query processing, retrieval, reranking, context construction, and answer generation. |
| `04-literature-review-workflow.md` | Automated literature review generation, cross-paper analysis, theme identification, and potential research gap detection. |
| `05-service-communication.md` | Communication between frontend, Java backend, Python AI service, database, Redis, and object storage. |

## 3. API Contracts

The `api-contracts/` directory defines the communication interfaces exposed by the system:

| Document | Description |
|---|---|
| `01-core-ai-service-api.md` | Internal REST APIs, headers, auth, ingestion, RAG, literature review, and job callbacks between Java Core and Python AI. |
| `02-frontend-core-api.md` | Public `/api/v1` REST & SSE endpoints, HTTP-only cookie auth, presigned uploads, and frontend integration standards. |
| `03-api-error-handling.md` | Standardized error envelope, centralized error code registry, retries, Resilience4j circuit breaking, and exception handling. |

## 4. Database Design

The `database-design/` directory documents the data models, schemas, and service ownership boundaries:

| Document | Description |
|---|---|
| `01-core-database-design.md` | `core_schema` (27 tables) owned by Java Spring Boot + Flyway: identity, workspaces, shared papers, chat, reviews, jobs, auditing. |
| `02-ai-database-design.md` | `ai_schema` (15 tables) owned by Python FastAPI + Alembic: pages, processing runs, chunks, pgvector embeddings, graph, analysis. |
| `03-entity-relationship-diagram.md` | Combined ERD diagrams, cross-schema UUID mappings, end-to-end data flows, and implementation order. |

### Database Ownership

The initial architecture uses PostgreSQL with logically separated schemas:

| Schema | Owner | Responsibility |
|---|---|---|
| `core_schema` | Java Spring Boot | Users, authentication, workspaces, papers, conversations, and application metadata. |
| `ai_schema` | Python FastAPI | Document chunks, embeddings, retrieval metadata, and AI processing records. |

Each service should access and modify only the data it owns.

## 5. Technology Stack Reference

| Layer | Technology |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Core Backend | Java, Spring Boot |
| AI Backend | Python, FastAPI |
| Primary Database | PostgreSQL |
| Vector Search | pgvector |
| Cache and Job Coordination | Redis |
| Background Processing | Celery |
| Object Storage | MinIO |
| Service Communication | Internal REST APIs |
| Service Discovery | Docker DNS |
| Fault Tolerance | Resilience4j |
| Real-time Updates | Server-Sent Events (SSE) |
| Monitoring and Tracing | OpenTelemetry |
| Local Development Infrastructure | Managed Cloud (Supabase PostgreSQL + `pgvector`, Upstash Redis, Supabase Storage — no Docker/MinIO required) |
| Production / Future Containers | Docker Compose (optional) |

See [infrastructure/README.md](../infrastructure/README.md) for the cloud infrastructure setup, Windows local development guide, and connectivity verification results.

Refer to `architecture/01-high-level-system-architecture.md` for the detailed architecture and technology decisions.

## 6. Recommended Reading Order

Follow this order when understanding the system:

1. **High-Level System Architecture** – Understand the overall architecture and component responsibilities.
2. **PDF Upload Workflow** – Understand how research papers enter the system and become searchable.
3. **RAG Query Workflow** – Understand how the system retrieves evidence and generates answers.
4. **Literature Review Workflow** – Understand how multiple research papers are analyzed together.
5. **Service Communication** – Understand how the different components communicate and exchange data.

## 7. Core Architecture Principles

ResearchMate follows these principles:

- **Separation of Responsibilities:** Java handles core application logic, while Python handles AI and RAG processing.
- **Modular Architecture:** Each application maintains clearly defined modules and responsibilities.
- **Evidence-Based Responses:** Research answers must be grounded in retrieved paper content and provide traceable citations.
- **Asynchronous Processing:** Resource-intensive operations such as PDF parsing, embedding generation, and literature review generation run through background workers.
- **Secure Communication:** Internal services communicate through authenticated APIs.
- **Scalability:** Components should be independently deployable and scalable when required.
- **Avoid Premature Complexity:** Start with Docker Compose and REST communication. Introduce additional infrastructure only when justified by actual requirements.
- **Maintainability:** Architecture, API contracts, and database changes should be documented as the system evolves.

## 8. Documentation Maintenance

Whenever a major architectural decision or workflow changes:

1. Update the corresponding documentation.
2. Keep API contracts synchronized with implementation.
3. Update database diagrams when the schema changes.
4. Document significant technology decisions and their reasoning.
5. Keep examples and architecture diagrams consistent with the actual implementation.

**Important:** Documentation should represent the implemented or formally agreed architecture, not merely planned features.

---

**Project:** ResearchMate – AI Research Paper Assistant  
**Documentation:** System Architecture and Technical Design  
**Status:** Initial Architecture Documentation