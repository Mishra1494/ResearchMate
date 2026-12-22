# Prompt 05 – Cloud Infrastructure Setup & Connectivity Verification

**Date:** 2026-12-22  
**Prompt Completion:** 100%  
**Project Milestone:** Managed cloud infrastructure (Supabase PostgreSQL + `pgvector`, Upstash Redis REST/TCP TLS, and private Supabase Storage `researchmate-papers`) integrated and verified end-to-end across Spring Boot, FastAPI, and Next.js on Windows without Docker or MinIO.

---

## 1. Prompt Requirements & Scope

- **Assigned Scope:** Configure and verify cloud infrastructure connectivity for the existing Windows-local Next.js (`3000`), Java Spring Boot (`8080`), and Python FastAPI (`8001`) applications.
- **Explicit Exclusions:** Do not install Docker, Docker Compose, MinIO, local PostgreSQL, or local Redis; do not introduce Kubernetes, Kafka, or Eureka; do not create application tables or execute Flyway/Alembic migrations; do not implement PDF parsing, chunking, embeddings, or RAG.
- **Cloud Services:**
  - **Database + Vector:** Supabase PostgreSQL + `pgvector` (SSL required)
  - **Cache & Queue:** Upstash Redis (REST HTTPS + TLS TCP `rediss://`)
  - **Object Storage:** Supabase Storage (private bucket `researchmate-papers`)

---

## 2. Repository Structure & Discrepancies Identified

- **Inspected:** Root `.env`, `.env.example`, `.gitignore`, `README.md`, `backend/core/`, `backend/ai/`, `frontend/`, `infrastructure/`, `scripts/`, `.agent/`, and `docs/`.
- **Discrepancy 1 (`docs/implementation/`):** `docs/implementation/` does not exist in the repository.
- **Discrepancy 2 (Local Docker/MinIO vs Managed Cloud):** Existing `docs/` assumed Docker Compose, local PostgreSQL/Redis, MinIO, and Python AI on port `8000`, whereas the Windows dev environment uses Supabase PostgreSQL/`pgvector`, Upstash Redis, Supabase Storage, and Python AI on `8001`.
- **Discrepancy 3 (`.env` Keys & URI-in-Password):** Root `.env` originally used `host`, `port`, `database`, `user` instead of `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`, `SUPABASE_DB_NAME`, `SUPABASE_DB_USER`, stored a percent-encoded `postgresql://` connection string in `SUPABASE_DB_PASSWORD`, and wrapped Upstash values in double quotes. Normalized cleanly while preserving all original credentials.

---

## 3. Files Created & Modified

### Created
- `infrastructure/README.md` — Cloud architecture, Supabase PostgreSQL/`pgvector`, Upstash Redis + Celery evaluation, Supabase Storage, Windows dev setup, env var reference, test results, and free-tier limitations.
- `backend/ai/app/core/database.py` — Async SQLAlchemy + `asyncpg` engine builder (`SSLMode`-aware) and `SELECT 1` health probe.
- `backend/ai/app/services/redis_client.py` — `UpstashRestClient` (`httpx.AsyncClient`) + `redis.asyncio` TLS TCP client (`rediss://`) + health check.
- `backend/ai/app/services/storage.py` — Provider-independent `StorageProvider` ABC and `SupabaseStorageProvider` (bucket check, upload, download, delete, signed upload/download URLs).
- `frontend/.env.local` (gitignored) — Public `NEXT_PUBLIC_*` values only (`NEXT_PUBLIC_APP_NAME`, `NEXT_PUBLIC_APP_ENV`, `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`).

### Modified
- `.env` (gitignored — normalized `SUPABASE_DB_*` keys, decoded raw DB password from URI, unquoted Upstash values) & `.env.example` (placeholders for all services).
- `backend/core/pom.xml` (added `spring-boot-starter-jdbc` and `org.postgresql:postgresql`) & `backend/core/src/main/resources/application.yml` (`spring.config.import` for `../../.env`, SSL PostgreSQL Hikari datasource).
- `backend/ai/requirements.txt` & `backend/ai/requirements-dev.txt` (added `httpx==0.29.0`, `sqlalchemy[asyncio]==2.1.10`, `asyncpg==0.32.0`, `psycopg[binary]==3.3.10`, `redis==8.2.1`).
- `backend/ai/app/core/config.py`, `backend/ai/app/main.py` (lifespan DB engine + `GET /ready` probe), `backend/ai/tests/test_health.py`, `backend/ai/.env.example`.
- `frontend/.env.example` & `frontend/src/config/env.ts` (added public Supabase URL & publishable key).
- `docs/Readme.md`, `backend/core/README.md`, `backend/ai/README.md`.

---

## 4. Connectivity & Verification Results

| Component | Status | Verification Summary |
|---|---|---|
| Supabase PostgreSQL | **PASS** | `psycopg` (`sslmode=require`) & `SQLAlchemy`/`asyncpg` connected to `PostgreSQL 17.12` on port `5432`, `SELECT 1` returned `1`. |
| `pgvector` | **PASS** | Enabled `vector 0.8.2` via `CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions`; cosine distance (`0.00853987`) and temp-table nearest-neighbor `(1, 0.0)` verified. |
| Spring Boot DB | **PASS** | HikariPool (`researchmate-core-pool`) acquired `PgConnection`; `/api/v1/health` → `200`, `/actuator/health` → `200` with `db.status="UP"`, `database="PostgreSQL"`. |
| FastAPI DB & Readiness | **PASS** | Live `GET /ready` → `200` `{"status":"READY","dependencies":{"database":"UP","redis":"UP","object_storage":"UP"}}`; `/api/v1/health` & `/health` → `200`. |
| Upstash Redis REST | **PASS** | `PING` (`PONG`), `SET` (`OK`), `GET` (`'ok'`), `DEL` (`1`), post-delete `GET` (`None`) all returned `HTTP 200`. |
| Upstash Redis TCP TLS | **PASS** | `rediss://` port `6379`: `PING` (`True`), `SET`/`GET`/`DEL`, and Celery probe `LPUSH` + `BRPOP` succeeded (`Redis 8.4.0`, `maxmemory_human: 64.000MB`). |
| Supabase Storage | **PASS** | Bucket `researchmate-papers` private (`public: False`, PDF MIME filter, `50 MB` limit); direct upload/download, signed download & upload URLs, and temporary file deletion verified (`400` on re-fetch). |
| Security Checks | **PASS** | Unauthenticated `/object/public/...`, `/object/authenticated/...`, and publishable-key-only requests returned `400`; `git check-ignore -v .env frontend/.env.local` confirmed Git exclusion; no secrets in `frontend/`. |
| Existing Test Suites | **PASS** | Java `.\mvnw.cmd clean test`: `4 passed`; Python `pytest -v`: `6 passed` & `ruff check .`: clean; Frontend `lint`, `typecheck`, `build`: exited `0`. |

---

## 5. Remaining Manual Actions & Limitations

- **Least-privilege DB roles (before migrations):** Both backends currently connect via the shared Supabase `postgres` pooler user. Create separate restricted DB roles for `core_schema` (Flyway) and `ai_schema` (Alembic) when implementing schema migrations.
- **Production SSL CA verification (optional):** Configure `SUPABASE_DB_SSL_MODE=verify-full` + `SUPABASE_DB_SSL_ROOT_CERT` with Supabase's root CA certificate before production deployment.
- **Upstash Free Tier & Celery:** `64 MB` maxmemory, command quotas, and idle TCP timeouts require `broker_use_ssl`, `socket_keepalive`, `health_check_interval`, bounded `broker_pool_limit`, and `--without-gossip --without-mingle --without-heartbeat` when Celery workers are introduced.
- **Supabase Session Pooler:** Keep HikariCP (`maximum-pool-size: 5`) and SQLAlchemy (`pool_size: 5`, `max_overflow: 5`) bounded, and reference `extensions.vector` (or include `extensions` in `search_path`).
