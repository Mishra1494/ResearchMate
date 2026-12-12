# Prompt 03 – Set Up Python and FastAPI for ResearchMate AI Backend (`python initial command`)

**Date:** 2026-12-12  
**Prompt Completion:** 100%  
**Project Milestone:** AI Backend foundation (`backend/ai/`) initialized, configured, tested, linted, and verified.

---

## 1. Prompt Requirements & Scope

- **Assigned Scope:** Python and FastAPI AI Backend environment setup ONLY inside `backend/ai/`.
- **Explicit Exclusions:** Do not install heavy AI/ML libraries (PyTorch, Transformers, LangChain, LlamaIndex, sentence-transformers); do not implement PDF parsing, RAG, Celery/Redis, PostgreSQL/pgvector, MinIO, LLM integrations, or authentication; do not introduce Kafka or Kubernetes; do not modify unrelated Java or frontend files or system environment variables.
- **Required Deliverables:**
  1. Inspect installed Python version, executable path, `pip`, and `venv` support on Windows, plus existing `backend/core/` and docs.
  2. Initialize modular FastAPI project under `backend/ai/` (`app/api/v1/`, `app/core/`, `app/schemas/`, `app/services/`, `workers/`, `tests/`).
  3. Manage dependencies via `requirements.txt` and `requirements-dev.txt`, plus tool config in `pyproject.toml` (pytest & Ruff).
  4. Configure Pydantic Settings (`researchmate-ai`, host `127.0.0.1`, port `8001`, `development` environment, configurable log level, `.env` loading, `.env.example`, no secrets/DB/Redis/MinIO yet).
  5. Implement FastAPI app with `/api/v1` router, `GET /api/v1/health`, lightweight `GET /health`, exception handling foundation, correlation-ID logging, and `/docs` OpenAPI in development.
  6. Create pytest + `TestClient` tests and `backend/ai/README.md`.
  7. Verify Python version, dependency installation, live `/api/v1/health`, `/health`, `/docs`, `pytest`, and `ruff check .`.

---

## 2. Completion Breakdown

| Task Item | Status | Completion |
|---|---|---:|
| Repository, `backend/core/`, & Python environment inspection | Completed | 100% |
| Project & packaging setup (`requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `.gitignore`, `.env.example`) | Completed | 100% |
| Virtual environment creation (`backend/ai/.venv`) & dependency install | Completed | 100% |
| Pydantic Settings, correlation-ID logging & standard exception handlers | Completed | 100% |
| FastAPI app (`GET /api/v1/health`, `GET /health`, `/docs`, `X-Request-ID` middleware) | Completed | 100% |
| Pytest suite (`tests/test_health.py`) & Ruff compliance | Completed | 100% |
| `backend/ai/README.md` documentation | Completed | 100% |
| Live validation (`pytest`, `ruff check .`, live Uvicorn HTTP checks) | Completed | 100% |

---

## 3. Environment & Version Decisions

- **Python Version Selected:** `Python 3.12.4` (`C:\Users\rosha\AppData\Local\Programs\Python\Python312\python.exe`, `pip 24.2` upgraded to `26.3.1` in `.venv`, `venv` supported).
- **FastAPI & Core Runtime Versions (`requirements.txt`):**
  - `fastapi==0.168.0`
  - `uvicorn[standard]==0.56.0`
  - `pydantic==2.14.4`
  - `pydantic-settings==2.16.4`
- **Development Dependencies (`requirements-dev.txt`):**
  - `pytest==9.2.0`
  - `httpx==0.29.0`
  - `ruff==0.17.7`
- **Alignment Notes:**
  - Local development binds to `127.0.0.1:8001` per task requirements (Docker Compose internal networking in `docs/api-contracts/01-core-ai-service-api.md` uses port `8000` and `/internal/v1/*` for future Core↔AI business endpoints).
  - Error envelopes and `X-Request-ID` correlation match `backend/core/` and `docs/api-contracts/03-api-error-handling.md`.

---

## 4. Implementation Details & Files Created

### Configuration, Packaging & Documentation
- `backend/ai/requirements.txt` — Pinned minimal FastAPI runtime dependencies.
- `backend/ai/requirements-dev.txt` — Pinned `pytest`, `httpx`, and `ruff`.
- `backend/ai/pyproject.toml` — `[tool.pytest.ini_options]` (`testpaths = ["tests"]`, `pythonpath = ["."]`) and `[tool.ruff]` (`target-version = "py312"`, `line-length = 100`, lint rules `E, F, I, UP, B`).
- `backend/ai/.gitignore` — Ignores `.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.env`, logs, and build artifacts.
- `backend/ai/.env.example` — Safe local defaults (`APP_NAME=researchmate-ai`, `APP_VERSION=0.1.0`, `APP_ENV=development`, `APP_HOST=127.0.0.1`, `APP_PORT=8001`, `LOG_LEVEL=INFO`).
- `backend/ai/README.md` — Documents Python/FastAPI/Uvicorn versions, architecture, folder responsibilities, `.venv` setup, install/run/test/lint commands, health endpoints, and environment variables.
- `backend/ai/.venv/` — Local Python 3.12.4 virtual environment (untracked via `.gitignore`).

### Python Application (`backend/ai/app/` & `workers/`)
- `backend/ai/app/__init__.py`
- `backend/ai/app/core/__init__.py`
- `backend/ai/app/core/config.py` — `Settings(BaseSettings)` loading `.env` and environment variables (`@lru_cache get_settings()`), `is_development` helper.
- `backend/ai/app/core/logging.py` — `request_id_ctx` (`ContextVar`), `RequestIdFilter`, and `configure_logging()` formatting `[researchmate-ai] [req:<request_id>]`.
- `backend/ai/app/core/exceptions.py` — `AIServiceException` and `register_exception_handlers()` for `AIServiceException`, `RequestValidationError` (`422`), `StarletteHTTPException`, and unhandled `Exception` (`500` without leaking tracebacks).
- `backend/ai/app/schemas/__init__.py`
- `backend/ai/app/schemas/common.py` — Pydantic v2 models (`ApiErrorDetail`, `ApiErrorResponse`, `ApiResponse[T]`, `HealthResponse`, `RootHealthResponse`).
- `backend/ai/app/api/__init__.py`, `backend/ai/app/api/v1/__init__.py`
- `backend/ai/app/api/v1/health.py` — `GET /api/v1/health` returning `{"success": true, "service": "researchmate-ai", "status": "UP"}`.
- `backend/ai/app/api/v1/router.py` — `api_v1_router` with `/api/v1` prefix.
- `backend/ai/app/main.py` — `create_app()` FastAPI factory, `X-Request-ID` HTTP middleware, `/docs` / `/redoc` / `/openapi.json` gated by `is_development`, lightweight `GET /health` (`{"status": "UP"}`), and `uvicorn.run` entrypoint.
- `backend/ai/app/services/__init__.py` & `backend/ai/workers/__init__.py` — Clean placeholder packages for future AI/RAG services and Celery workers.

### Tests (`backend/ai/tests/`)
- `backend/ai/tests/__init__.py`
- `backend/ai/tests/test_health.py` — 5 tests using FastAPI `TestClient`:
  1. `test_app_imports_and_metadata`
  2. `test_v1_health_returns_up` (`200`, `X-Request-ID`, `success=true`, `service="researchmate-ai"`, `status="UP"`)
  3. `test_root_health_returns_up` (`200`, `{"status": "UP"}`)
  4. `test_not_found_uses_standard_error_envelope` (`404`, `RESOURCE_NOT_FOUND`, echoed `X-Request-ID`, `timestamp`)
  5. `test_openapi_docs_available_in_development` (`200` on `/docs` and `/openapi.json`)

---

## 5. Activation, Run, Test & Lint Commands

From `E:\ReasearchMATEParent\ResearchMate\backend\ai`:

```powershell
# Activate virtual environment
.venv\Scripts\Activate.ps1

# Install dependencies
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt

# Run server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001

# Run tests & linter
pytest
ruff check .
```

---

## 6. Verification Results

- **Pytest (`.\.venv\Scripts\pytest.exe -v`):** `5 passed, 1 warning in 0.72s` *(third-party `StarletteDeprecationWarning` inside `fastapi/testclient.py` regarding `httpx` vs `httpx2`)*.
- **Ruff (`.\.venv\Scripts\ruff.exe check .`):** `All checks passed!`
- **Live Server Verification (`uvicorn app.main:app --host 127.0.0.1 --port 8001`):**
  - `GET http://127.0.0.1:8001/api/v1/health` → `200 OK`, header `X-Request-ID: 97fdfd82-4595-4d57-b89f-50e648fa426b`, body `{"success":true,"service":"researchmate-ai","status":"UP"}`.
  - `GET http://127.0.0.1:8001/health` → `200 OK`, body `{"status":"UP"}`.
  - `GET http://127.0.0.1:8001/docs` → `200 OK` (1022 bytes HTML).
  - `GET http://127.0.0.1:8001/openapi.json` → `200 OK` (OpenAPI `3.1.0` JSON).
  - Stopped server cleanly after verification (port `8001` verified free).
- **Isolation Check:** `git status --short` confirmed no unrelated components (`backend/core/`, `frontend/`, `infrastructure/`, `scripts/`, root `README.md`, `.gitignore`, `.env`, `.env.example`) were modified.

---

## 7. Remaining Manual / Next Steps

- Optional: Copy `backend/ai/.env.example` to `backend/ai/.env` for local overrides.
- Next milestones (out of scope for Prompt 03): PostgreSQL + `pgvector` / SQLAlchemy / Alembic (`ai_schema`), Redis + Celery workers, MinIO integration, `/internal/v1/*` routes, and LLM/embedding provider abstractions.
