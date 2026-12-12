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
| Testing & Linting | `pytest` (`9.2.0`), `httpx` (`0.29.0`), `ruff` (`0.17.7`) |

---

## Architecture & Folder Responsibilities

```text
backend/ai/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── health.py        # GET /api/v1/health endpoint
│   │       └── router.py        # Aggregates /api/v1 route modules
│   ├── core/
│   │   ├── config.py            # Pydantic Settings environment configuration
│   │   ├── exceptions.py        # AIServiceException & standard FastAPI error handlers
│   │   └── logging.py           # Request-ID-aware logging setup
│   ├── schemas/
│   │   └── common.py            # Shared response, error, and health schemas
│   ├── services/                # AI/RAG domain services (upcoming tasks)
│   └── main.py                  # FastAPI app factory, middleware, and root /health
├── workers/                     # Background Celery workers (upcoming tasks)
├── tests/
│   └── test_health.py           # Pytest + TestClient suite
├── .env.example                 # Safe local environment defaults
├── .gitignore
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

> **Note:** Database, Redis, MinIO, Celery, and external LLM provider settings will be added in subsequent integration tasks.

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
