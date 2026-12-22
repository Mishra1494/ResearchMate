# ResearchMate — AI-Powered Research Paper Assistant

**ResearchMate** is a modular, multi-service AI research paper assistant designed for workspace-scoped paper organization, hybrid Retrieval-Augmented Generation (RAG) Q&A with verifiable page-level citations, and structured cross-paper analysis.

---

## System Architecture

ResearchMate separates user-facing application business logic from AI/RAG processing across two independent backend services backed by schema-isolated managed PostgreSQL (`pgvector`), cloud Redis, and private object storage:

```mermaid
flowchart TD
    FE["Frontend: Next.js 16 / React 19 (localhost:3000)"]
    CORE["Core Backend: Java Spring Boot 4.2 (localhost:8080)"]
    AI["AI Backend: Python FastAPI 0.168 (127.0.0.1:8001)"]

    subgraph DB["Supabase PostgreSQL 17.12 (SSL Session Pooler)"]
        CS["core_schema (27 tables • Flyway)"]
        AS["ai_schema (15 tables • Alembic)"]
        EXT["extensions (pgvector 0.8.2)"]
    end

    REDIS["Upstash Redis 8.4 (REST + rediss:// TLS)"]
    STORE["Supabase Storage (Private bucket: researchmate-papers)"]
    LLM["External LLM / Embedding / Reranker Providers"]

    FE -->|"Public REST / SSE (/api/v1)"| CORE
    CORE -->|"Internal REST (/internal/v1 • Bearer token)"| AI
    CORE -->|"researchmate_core_user (DML)"| CS
    AI -->|"researchmate_ai_user (DML)"| AS
    AS -.->|"Vector operators & HNSW"| EXT
    AI --> REDIS
    CORE -.->|"Signed URLs / Object refs"| STORE
    AI -->|"PDF reads"| STORE
    AI --> LLM
```

### Architectural & Security Boundaries

- **Frontend (`frontend/`):** Communicates **only** with the Java Core Backend (`NEXT_PUBLIC_API_BASE_URL`). Never communicates directly with Python FastAPI or receives database/storage secrets.
- **Core Backend (`backend/core/`):** Owns authentication & OAuth identity linking (`LOCAL` + `GOOGLE`), users, RBAC roles, workspaces & invitations, shared global `papers` & PDF version metadata (`paper_files`), workspace-level conversations/messages & citation snapshots, literature review records, job orchestration (`processing_jobs`), and auditing.
- **AI Backend (`backend/ai/`):** Owns PDF text extraction (`document_pages`), reprocessing history (`document_processing_runs`), chunks & FTS (`document_chunks`), vector embeddings (`embedding_models`, `chunk_embeddings` using `extensions.vector`), AI execution jobs, hybrid RAG query runs & retrieval traces (`ai_query_runs`, `retrieval_results`), knowledge graph nodes/edges/evidence, and research analysis outputs.
- **Strict Database Isolation:** Both backends share Supabase PostgreSQL over TLS (`sslmode=require`), isolated into `core_schema` and `ai_schema` with dedicated least-privilege runtime accounts (`researchmate_core_user`, `researchmate_ai_user`) and migration owners (`researchmate_core_migrator`, `researchmate_ai_migrator`). Cross-service references exchange UUIDs via authenticated internal APIs—never cross-schema foreign keys.

---

## Technology Stack

| Layer | Technology & Verified Versions |
|---|---|
| **Frontend** | Next.js `16.5.1` (App Router, TypeScript), React `19.3.1`, Tailwind CSS `4.3.3`, TanStack Query `^5.108.7`, Axios `^1.22.0`, Zustand `^5.1.0`, React Hook Form + Zod, Lucide React |
| **Core Backend** | Java (`21` target, tested on JDK `22`), Spring Boot `4.2.0` (`Web MVC`, `Spring Data JPA` / `Hibernate 7`, `Flyway 12`, `Bean Validation`, `Actuator`, `RestClient`), Maven Wrapper |
| **AI Backend** | Python `3.12`, FastAPI `0.168.0`, Uvicorn `0.56.0`, Pydantic v2 (`2.14.4`), SQLAlchemy `2.1.10` (`asyncpg` `0.32.0`), Alembic `1.20.1`, `pgvector` `0.5.1`, `httpx` `0.29.0`, `redis` `8.2.1` |
| **Database & Vectors** | Managed Supabase PostgreSQL `17.12` + `pgvector` `0.8.2` (`extensions` schema, HNSW `vector_cosine_ops` + PostgreSQL GIN English full-text search) |
| **Cache & Storage** | Upstash Redis `8.4.0` (HTTPS REST + TLS TCP `rediss://`) & private Supabase Storage bucket (`researchmate-papers`) |

---

## Repository Structure

```text
ResearchMate/
├── backend/
│   ├── core/                       # Java Spring Boot Core Backend
│   │   ├── src/main/java/com/researchmate/
│   │   │   ├── ai/                 # Internal Core->AI RestClient (AiQueryClient) & DTOs
│   │   │   ├── audit/              # AuditLogEntity & repository
│   │   │   ├── common/             # RequestIdFilter, ErrorCode, GlobalExceptionHandler, ApiResponse
│   │   │   ├── conversation/       # Conversations, messages, citations, feedback JPA layer
│   │   │   ├── health/             # GET /api/v1/health
│   │   │   ├── identity/           # Users, identities, refresh tokens, roles JPA layer
│   │   │   ├── job/                # Processing jobs & job events JPA layer
│   │   │   ├── literature/         # Literature reviews, sections & citations JPA layer
│   │   │   ├── paper/              # Shared papers, authors, PDF versions, workspace links, tags
│   │   │   ├── usage/              # User preferences & usage telemetry JPA layer
│   │   │   └── workspace/          # Workspaces, members & invitations JPA layer
│   │   └── src/main/resources/db/migration/
│   │       └── V1..V8              # Flyway migrations creating all 27 Core tables
│   └── ai/                         # Python FastAPI AI Backend
│       ├── alembic/versions/       # Alembic revisions 001..008 creating all 15 AI tables
│       ├── app/
│       │   ├── api/v1/             # Public/container health probes (/api/v1/health)
│       │   ├── api/internal/v1/    # Authenticated internal APIs (POST /internal/v1/queries)
│       │   ├── core/               # Settings, async engine/session, logging, error handlers, auth
│       │   ├── database/           # SQLAlchemy 2 models (15 tables) & async repositories
│       │   ├── rag/                # Query processing, HybridRetriever, RRF, context & citation validation
│       │   ├── schemas/            # Pydantic request/response contracts
│       │   └── services/           # Redis, Supabase Storage & provider-independent Embedding/Reranker/LLM adapters
│       ├── workers/                # Background worker package (upcoming PDF ingestion & analysis)
│       └── tests/                  # Pytest unit & live Supabase integration suites
├── frontend/                       # Next.js App Router Web Application
├── docs/                           # Architecture, API contracts, DB design & implementation guides
├── infrastructure/                 # Cloud infrastructure & connectivity documentation
├── .env.example                    # Environment template (placeholders only)
└── README.md
```

---

## Implemented Foundation & Pipeline Status

| Phase | Scope | Status |
|---|---|---|
| **Core & AI Service Setup** | Spring Boot (`backend/core/`), FastAPI (`backend/ai/`), Next.js (`frontend/`) | Completed |
| **Cloud Infrastructure** | Supabase PostgreSQL + `pgvector`, Upstash Redis (REST + TLS), private Supabase Storage | Verified |
| **Database Foundation** | `core_schema` & `ai_schema` roles, least-privilege grants, Flyway + Alembic runners | Completed |
| **Core Schema (27 Tables)** | Flyway `V1`–`V8`, 27 JPA entities + repositories, constraints & isolation checks | Completed |
| **AI Schema (15 Tables)** | Alembic `001`–`008`, SQLAlchemy models, async repositories, HNSW & FTS GIN indexes | Completed |
| **RAG Query Pipeline** | Hybrid pgvector + FTS + RRF retrieval, reranker + fallback, context builder, citation validation, `INSUFFICIENT_EVIDENCE`, `/internal/v1/queries`, Java `AiQueryClient` | Implemented & unit/Supabase tested |
| **Upcoming Milestones** | PDF ingestion pipeline & Celery workers, Auth/Workspace/Paper/Chat REST & SSE APIs, Literature Review & Knowledge Graph workflows | Planned |

> **RAG Note:** External LLM, embedding, and cross-encoder API keys are configured via environment variables (`EMBEDDING_API_KEY`, `LLM_API_KEY`, `RERANKER_API_KEY`, `AI_SERVICE_TOKEN`). Until Prompt 09 (PDF Ingestion) and provider API keys are configured, RAG retrieval and persistence are tested against Supabase test chunks with mocked external model responses.

---

## Local Development Setup (Windows)

> Docker, Docker Compose, and MinIO are **not required** for local development; all three services run natively and connect to Supabase and Upstash.

### 1. Environment Configuration

Copy `.env.example` to `.env` at the repository root (and `frontend/.env.example` to `frontend/.env.local` for Next.js public variables). Never commit `.env` or `.env.local`.

See [.env.example](.env.example) and [infrastructure/README.md](infrastructure/README.md) for all required variables (`CORE_DB_*`, `CORE_MIGRATION_DB_*`, `AI_DB_*`, `AI_MIGRATION_DB_*`, `SUPABASE_STORAGE_BUCKET`, `SUPABASE_SECRET_KEY`, `UPSTASH_REDIS_*`, `REDIS_URL`, `AI_SERVICE_TOKEN`, `EMBEDDING_*`, `LLM_*`).

### 2. Core Backend (Java Spring Boot — Port `8080`)

Requirements: JDK 21+ (`JAVA_HOME` / `PATH`). Maven Wrapper is included.

```powershell
cd backend/core
.\mvnw.cmd test               # Runs unit, JPA schema-validation & AiQueryClient tests
.\mvnw.cmd spring-boot:run    # Starts Core on http://localhost:8080 (auto-validates Flyway V1-V8)
```

- Health: `GET http://localhost:8080/api/v1/health`
- Actuator: `GET http://localhost:8080/actuator/health` and `GET http://localhost:8080/actuator/flyway`

### 3. AI Backend (Python FastAPI — Port `8001`)

Requirements: Python `3.12`.

```powershell
cd backend/ai
.venv\Scripts\Activate.ps1
# If creating a fresh venv:
# python -m venv .venv; .venv\Scripts\Activate.ps1; python -m pip install -r requirements.txt -r requirements-dev.txt

alembic upgrade head          # Applies 001..008 to ai_schema using AI_MIGRATION_DB_USER
ruff check .                  # Lint checks
pytest -v                     # Unit + live Supabase integration tests
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

- Liveness / Health: `GET http://127.0.0.1:8001/health`, `GET http://127.0.0.1:8001/api/v1/health`
- Readiness (DB + Redis + Storage): `GET http://127.0.0.1:8001/ready`
- Internal RAG Endpoint: `POST http://127.0.0.1:8001/internal/v1/queries` (requires `Authorization: Bearer <AI_SERVICE_TOKEN>`)

### 4. Frontend (Next.js — Port `3000`)

Requirements: Node.js LTS & npm.

```powershell
cd frontend
npm install
npm run lint
npm run typecheck
npm run dev                   # Starts Next.js on http://localhost:3000
```

---

## Documentation Index

- **Master Docs Index:** [docs/Readme.md](docs/Readme.md)
- **Architecture Workflows:** [High-Level Architecture](docs/architecture/01-high-level-system-architecture.md) · [PDF Upload](docs/architecture/02-pdf-upload-workflow.md) · [RAG Query](docs/architecture/03-rag-query-workflow.md) · [Literature Review](docs/architecture/04-literature-review-workflow.md) · [Service Communication](docs/architecture/05-service-communication.md)
- **API Contracts:** [Core–AI Internal API](docs/api-contracts/01-core-ai-service-api.md) · [Frontend–Core API](docs/api-contracts/02-frontend-core-api.md) · [Error Handling](docs/api-contracts/03-api-error-handling.md)
- **Database Design:** [Core DB Design (27 Tables)](docs/database-design/01-core-database-design.md) · [AI DB Design (15 Tables)](docs/database-design/02-ai-database-design.md) · [Combined ERD](docs/database-design/03-entity-relationship-diagram.md)
- **Implementation Guides:**
  - [Cloud Infrastructure Setup](infrastructure/README.md)
  - [06 – Database Foundation](docs/implementation/06-database-foundation.md)
  - [07 – Core Database Schema](docs/implementation/07-core-database-schema.md)
  - [08 – AI Database Implementation](docs/implementation/08-ai-database-implementation.md)
  - [10 – RAG Query Pipeline](docs/implementation/10-rag-query-pipeline.md)
- **Service READMEs:** [Frontend README](frontend/README.md) · [Core Backend README](backend/core/README.md) · [AI Backend README](backend/ai/README.md)
