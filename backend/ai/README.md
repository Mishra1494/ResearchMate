# ResearchMate AI Backend

The **ResearchMate AI Backend** is the internal Python + FastAPI service responsible for document processing, Retrieval-Augmented Generation (RAG), research analysis, and literature review generation.

It communicates with the **Java Spring Boot Core Backend** over internal REST APIs and is **not** called directly by the frontend.

---

## Technology Stack

| Component | Version / Detail |
|---|---|
| Python | `3.12` (verified on `3.12.4`) |
| FastAPI | `0.168.0` |
| Uvicorn | `0.56.0` (`uvicorn[standard]`) |
| Pydantic | `2.14.4` (Pydantic v2) |
| Pydantic Settings | `2.16.4` |
| Database & Migrations | SQLAlchemy `2.1.10` (`asyncpg` `0.32.0`), Alembic `1.20.1`, `pgvector` `0.5.1` |
| Testing & Linting | `pytest` (`9.2.0`), `httpx` (`0.29.0`), `ruff` (`0.17.7`) |

---

## Architecture & Folder Responsibilities

```text
backend/ai/
├── alembic/
│   ├── env.py                   # Asyncpg Alembic runner scoped strictly to ai_schema
│   └── versions/                # Migrations 001_initial_ai_schema .. 008_create_analysis_tables
├── app/
│   ├── api/
│   │   ├── internal/
│   │   │   └── v1/
│   │   │       ├── queries.py   # POST /internal/v1/queries authenticated RAG endpoint
│   │   │       └── router.py    # Aggregates /internal/v1 endpoints
│   │   └── v1/
│   │       ├── health.py        # GET /api/v1/health endpoint
│   │       └── router.py        # Aggregates /api/v1 route modules
│   ├── core/
│   │   ├── config.py            # Pydantic Settings environment configuration
│   │   ├── database.py          # Async SQLAlchemy engine, Base, session dependency & health
│   │   ├── exceptions.py        # AIServiceException & standard FastAPI error handlers
│   │   ├── logging.py           # Request-ID-aware logging setup
│   │   └── security.py          # Internal service-to-service Bearer auth dependency
│   ├── database/
│   │   ├── models/              # 15 SQLAlchemy models across 7 domain modules (ai_schema)
│   │   ├── repositories/        # Async Document, Chunk, Embedding, AIJob & Query repositories
│   │   └── session.py           # Database session/Base exports
│   ├── rag/                     # Query processing, RRF fusion, retriever, context & citations
│   ├── schemas/
│   │   ├── common.py            # Shared response, error, and health schemas
│   │   └── rag.py               # Internal RAG request/response contract schemas
│   ├── services/
│   │   ├── providers/           # Provider-independent Embedding, Reranker & LLM interfaces
│   │   └── ...                  # Redis & Supabase Storage clients
│   └── main.py                  # FastAPI app factory, middleware, /health & /ready
├── workers/                     # Background Celery workers (upcoming tasks)
├── tests/
│   ├── test_health.py           # Health, config, and schema isolation tests
│   ├── test_database_models.py  # SQLAlchemy model, pgvector, constraint & repository tests
│   ├── test_rag_pipeline.py     # Modular RAG pipeline unit tests (mocked providers)
│   └── test_rag_supabase_integration.py  # Live Supabase hybrid RAG & persistence test
├── .env.example                 # Safe local environment defaults
├── .gitignore
├── alembic.ini                  # Alembic configuration
├── pyproject.toml               # pytest & Ruff configuration
├── requirements.txt             # Runtime dependencies
├── requirements-dev.txt           # Development & test dependencies
└── README.md
```

---

## Environment Variables

Copy `.env.example` to `.env` for local overrides if needed (never commit `.env` or secrets):

| Variable | Default | Description |
|---|---|---|
| `APP_NAME` | `researchmate-ai` | Service identifier |
| `APP_VERSION` | `0.1.0` | Application version |
| `APP_ENV` | `development` | Environment (`development`, `staging`, `production`) |
| `APP_HOST` | `127.0.0.1` | Default server bind host |
| `APP_PORT` | `8001` | Default server bind port |
| `LOG_LEVEL` | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `EMBEDDING_DIMENSIONS` | `1536` | Vector dimension (`1..2000`) for `chunk_embeddings.embedding` |

> **Note:** FastAPI loads runtime (`AI_DB_*`), Alembic migration (`AI_MIGRATION_DB_*`), Upstash Redis, and Supabase Storage settings from the root `.env` (or `backend/ai/.env`), scopes SQLAlchemy + Alembic strictly to `ai_schema` (with `extensions` in `search_path` for `extensions.vector`), and exposes dependency readiness at `GET /ready`. See [docs/implementation/06-database-foundation.md](../../docs/implementation/06-database-foundation.md), [docs/implementation/08-ai-database-implementation.md](../../docs/implementation/08-ai-database-implementation.md), and [docs/implementation/10-rag-query-pipeline.md](../../docs/implementation/10-rag-query-pipeline.md).

---

## Local Setup (Windows PowerShell)

From `backend/ai/`:

```powershell
# 1. Create the virtual environment (if not already present)
python -m venv .venv

# 2. Activate the virtual environment
.venv\Scripts\Activate.ps1

# 3. Install runtime and development dependencies
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

> **Note:** On Windows PowerShell, if script execution is restricted for the current session, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` before activating `.venv\Scripts\Activate.ps1`.

---

## Running the Application

From `backend/ai/` with `.venv` activated:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Or run directly with Python (reads `APP_HOST` and `APP_PORT` from environment/`.env`):

```powershell
python -m app.main
```

OpenAPI interactive documentation (enabled when `APP_ENV=development`):
- Swagger UI: `http://127.0.0.1:8001/docs`
- OpenAPI JSON: `http://127.0.0.1:8001/openapi.json`

---

## Health Endpoints

### Versioned Health Check

```http
GET /api/v1/health
```

Response (`200 OK`):

```json
{
  "success": true,
  "service": "researchmate-ai",
  "status": "UP"
}
```

### Root Liveness Probe (Docker / Infrastructure)

```http
GET /health
```

Response (`200 OK`):

```json
{
  "status": "UP"
}
```

---

## Running Tests & Linting

From `backend/ai/` with `.venv` activated:

```powershell
# Run pytest suite
pytest

# Run Ruff linter
ruff check .
```
