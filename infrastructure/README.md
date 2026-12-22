# ResearchMate – Cloud Infrastructure Setup & Verification

> **Development Environment Note:** Docker, Docker Compose, local PostgreSQL, local Redis, and MinIO are **not required** for the current Windows development environment. All three application services run natively on Windows and connect directly to managed cloud services.

---

## 1. Cloud Infrastructure Architecture

| Layer | Technology | Runtime / Location | Port / Access |
|---|---|---|---|
| Frontend | Next.js (`16.5.1`) | Windows local | `http://localhost:3000` |
| Core Backend | Java Spring Boot (`4.2.0`) | Windows local | `http://localhost:8080` |
| AI Backend | Python FastAPI (`0.168.0`) | Windows local | `http://127.0.0.1:8001` |
| Database + Vector | Supabase PostgreSQL (`17.12`) + `pgvector` (`0.8.2`) | Cloud (SSL required) | `5432` (Session Pooler) |
| Cache & Queue | Upstash Redis (`8.4.0`) | Cloud (REST HTTPS + TLS TCP) | `443` (REST), `6379` (`rediss://`) |
| Object Storage | Supabase Storage | Cloud (Private bucket) | HTTPS REST + Signed URLs |

### Ownership & Security Boundaries
- **Core Schema (`core_schema`):** Owned exclusively by Java Spring Boot (future Flyway migrations).
- **AI Schema (`ai_schema`):** Owned exclusively by Python FastAPI (future Alembic migrations).
- **Object Storage (`researchmate-papers`):** Private bucket accessed from trusted backends via `SUPABASE_SECRET_KEY` (and short-lived signed upload/download URLs for browser transfers). Never expose `SUPABASE_SECRET_KEY` or database credentials to Next.js.

---

## 2. Supabase PostgreSQL Setup

- **Connection endpoint:** Supabase Session Pooler (`aws-0-ap-southeast-1.pooler.supabase.com:5432`, database `postgres`).
- **SSL requirement:** `SUPABASE_DB_SSL_MODE=require`.
  - **Spring Boot (`backend/core/`):** Configured via `spring-boot-starter-jdbc` + `org.postgresql:postgresql` using `jdbc:postgresql://${SUPABASE_DB_HOST}:${SUPABASE_DB_PORT}/${SUPABASE_DB_NAME}?sslmode=${SUPABASE_DB_SSL_MODE}&prepareThreshold=0`.
  - **FastAPI (`backend/ai/`):** Configured via `sqlalchemy[asyncio]` + `asyncpg` (`app/core/database.py`), mapping `SUPABASE_DB_SSL_MODE=require` to encrypted TLS transport (or full CA verification when `verify-ca` / `verify-full` + `SUPABASE_DB_SSL_ROOT_CERT` are set).

---

## 3. `pgvector` Setup

- **Status:** Enabled (`vector` version `0.8.2`) inside Supabase's `extensions` schema (`extensions.vector`).
- **How to enable manually in Supabase (if starting from a new project):**
  1. **Supabase Dashboard:** Go to **Database** → **Extensions**, search for `vector`, and enable it into the `extensions` schema.
  2. **Or SQL Editor:**
     ```sql
     CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;
     ```
- **Schema usage note:** Because the extension is installed in the `extensions` schema, reference `extensions.vector` (or ensure `extensions` is included in `search_path`).

---

## 4. Upstash Redis Setup

Upstash exposes two distinct connection interfaces:

1. **REST API (`UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN`):**
   - Used for lightweight HTTP-based cache/state operations (`UpstashRestClient` in `backend/ai/app/services/redis_client.py`).
   - Do **not** substitute REST credentials for `REDIS_URL`.
2. **TLS TCP (`REDIS_URL` with `rediss://`):**
   - Used for standard Redis protocol clients (`redis.asyncio.from_url` in `backend/ai/app/services/redis_client.py`).

### Celery Compatibility Evaluation (Upstash Free Tier)
- Verified `LPUSH` / `BRPOP`, `PING`, `SET`, `GET`, and `DEL` over `rediss://` (`Redis 8.4.0`).
- **Free-tier limitations:** `maxmemory` is **64 MB**, idle TCP connections drop after inactivity, and command quotas apply.
- **Recommendations before enabling Celery workers:**
  - Configure `broker_use_ssl`, `socket_keepalive`, `health_check_interval`, and bounded `broker_pool_limit`.
  - Disable Celery gossip, mingle, and worker heartbeats (`--without-gossip --without-mingle --without-heartbeat`) to prevent excessive Redis command consumption.
  - Keep PostgreSQL (`core_schema.processing_jobs` / `ai_schema.ai_processing_jobs`) as the durable source of truth and avoid storing large result payloads in Upstash Redis.

---

## 5. Supabase Storage Setup

- **Bucket:** `researchmate-papers` (`public: false`, `file_size_limit: 52428800` / 50 MB, `allowed_mime_types: ["application/pdf"]`).
- **Provider abstraction:** `StorageProvider` ABC and `SupabaseStorageProvider` in `backend/ai/app/services/storage.py`.
- **Security model:**
  - Unauthenticated `/object/public/...`, unauthenticated `/object/authenticated/...`, and publishable-key-only requests are rejected (`HTTP 400`).
  - Backends authenticate with `SUPABASE_SECRET_KEY` and issue short-lived signed upload/download URLs (`POST /storage/v1/object/upload/sign/...` and `POST /storage/v1/object/sign/...`) when direct browser transfers are required.

---

## 6. Required Environment Variables

All local secrets live in the root `.env` (ignored by Git). Templates with placeholders are stored in `.env.example`, `backend/ai/.env.example`, and `frontend/.env.example`.

| Variable | Owner / Consumers | Purpose |
|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Frontend, AI Backend | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Frontend | Public client key (no privileged storage/DB access) |
| `SUPABASE_DB_HOST` | Core Backend, AI Backend | Supabase PostgreSQL host |
| `SUPABASE_DB_PORT` | Core Backend, AI Backend | PostgreSQL port (`5432`) |
| `SUPABASE_DB_NAME` | Core Backend, AI Backend | Database name (`postgres`) |
| `SUPABASE_DB_USER` | Core Backend, AI Backend | Database username |
| `SUPABASE_DB_PASSWORD` | Core Backend, AI Backend | Database password (never commit) |
| `SUPABASE_DB_SSL_MODE` | Core Backend, AI Backend | SSL mode (`require`) |
| `SUPABASE_STORAGE_BUCKET` | Core Backend, AI Backend | Private PDF bucket (`researchmate-papers`) |
| `SUPABASE_SECRET_KEY` | Core Backend, AI Backend | Backend-only Supabase secret key |
| `UPSTASH_REDIS_REST_URL` | AI Backend | Upstash Redis REST endpoint |
| `UPSTASH_REDIS_REST_TOKEN` | AI Backend | Upstash Redis REST bearer token |
| `REDIS_URL` | Core Backend, AI Backend | Upstash `rediss://` TLS TCP URL |

---

## 7. Windows Local Development Instructions

1. **Java Core Backend (`backend/core/`):**
   ```powershell
   cd backend/core
   .\mvnw.cmd test
   .\mvnw.cmd spring-boot:run
   ```
   Spring Boot automatically imports `../../.env` via `spring.config.import` in `application.yml`.
2. **Python AI Backend (`backend/ai/`):**
   ```powershell
   cd backend/ai
   .venv\Scripts\Activate.ps1
   pytest
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
   ```
   FastAPI automatically reads the root `.env` via `pydantic-settings`.
3. **Next.js Frontend (`frontend/`):**
   Ensure `frontend/.env.local` has only `NEXT_PUBLIC_*` variables (no secrets), then:
   ```powershell
   cd frontend
   npm run lint
   npm run build
   npm run dev
   ```

---

## 8. Connectivity Verification Summary (2026-12-22)

- **Supabase PostgreSQL:** `PASS` — `PostgreSQL 17.12` via `psycopg`, `asyncpg`/`SQLAlchemy`, and Spring Boot `HikariPool` (`/actuator/health` `db: UP`).
- **`pgvector`:** `PASS` — `vector 0.8.2` enabled in `extensions`; cosine distance (`<=>`) and temp-table nearest-neighbor (`<->`) verified.
- **Upstash Redis REST:** `PASS` — `PING`, `SET`, `GET`, `DEL`, and post-delete verification succeeded (`HTTP 200`).
- **Upstash Redis TCP TLS:** `PASS` — `rediss://` `PING`, `SET`, `GET`, `DEL`, and `LPUSH`/`BRPOP` probe succeeded (`Redis 8.4.0`).
- **Supabase Storage (`researchmate-papers`):** `PASS` — Private bucket verified (`public: false`, PDF MIME filter, 50 MB limit), upload/download byte match, signed download & signed upload URLs verified, temporary objects deleted (`400` on re-fetch), and unauthenticated/publishable-key-only access rejected (`400`).

---

## 9. Known Free-Tier Limitations

- **Supabase Free Tier:** Connection pooling limits (`5432` Session Pooler has bounded concurrent connections — Hikari/SQLAlchemy pools kept small at max `5`), database size cap (`500 MB`), storage cap (`1 GB`, 50 MB per-object limit configured on `researchmate-papers`), and project pausing after extended inactivity.
- **Upstash Free Tier:** `64 MB` memory limit, daily/monthly command caps, and idle connection timeouts requiring keepalive and minimal Celery polling/gossip overhead.
