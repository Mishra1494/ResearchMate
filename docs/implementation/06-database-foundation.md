# 06 – Database Foundation & Migration Setup

**Project:** ResearchMate – AI Research Paper Assistant  
**Phase:** Database Foundation & Migration Infrastructure  
**Database:** Managed Supabase PostgreSQL (`17.12`) + `pgvector` (`0.8.2`)  
**Migration Tools:** Flyway (`core_schema`) & Alembic (`ai_schema`)

---

## 1. Database Architecture

ResearchMate uses a single managed **Supabase PostgreSQL** database with two logically isolated application schemas and Supabase's managed extension schema:

| Schema | Owner | Managed By | Responsibility |
|---|---|---|---|
| `core_schema` | `researchmate_core_migrator` | Java Spring Boot / Flyway | Users, auth, workspaces, papers metadata, conversations, reviews, jobs, auditing |
| `ai_schema` | `researchmate_ai_migrator` | Python FastAPI / Alembic | AI documents, pages, processing runs, chunks, pgvector embeddings, graph, retrieval, analysis |
| `extensions` | `postgres` (Supabase) | Supabase | PostgreSQL extensions including `vector` (`0.8.2`) |

- No cross-schema foreign keys exist between `core_schema` and `ai_schema`.
- Cross-service references use stable UUIDs exchanged via authenticated internal REST APIs.

---

## 2. Schema Ownership & Database Roles

Four least-privilege PostgreSQL roles enforce strict separation between runtime DML and DDL migrations, and between Core and AI schemas:

| Role | Type | Schema Access | Privileges | `search_path` |
|---|---|---|---|---|
| `researchmate_core_migrator` | Migration Owner (Java) | `core_schema` (owner) | DDL + DML on `core_schema`; `USAGE` on `extensions`; **no access** to `ai_schema` | `core_schema, extensions` |
| `researchmate_core_user` | Runtime (Java) | `core_schema` (`USAGE`) | `SELECT, INSERT, UPDATE, DELETE` on tables and `USAGE, SELECT` on sequences in `core_schema`; **no DDL**; **no access** to `ai_schema` or `public` DDL | `core_schema, extensions` |
| `researchmate_ai_migrator` | Migration Owner (Python) | `ai_schema` (owner) | DDL + DML on `ai_schema`; `USAGE` on `extensions`; **no access** to `core_schema` | `ai_schema, extensions` |
| `researchmate_ai_user` | Runtime (Python) | `ai_schema` (`USAGE`) | `SELECT, INSERT, UPDATE, DELETE` on tables and `USAGE, SELECT` on sequences in `ai_schema`; `USAGE` on `extensions`; **no DDL**; **no access** to `core_schema` or `public` DDL | `ai_schema, extensions` |

All four roles are created with `NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT` and `REVOKE ALL ON SCHEMA ... FROM PUBLIC` on both application schemas.

> **Important Security Rule:** Never use the Supabase `postgres` admin role as a permanent runtime credential for Spring Boot or FastAPI.

---

## 3. Environment Variable Configuration

Runtime and migration credentials are separated in root `.env` (gitignored), with placeholders documented in `.env.example` and `backend/ai/.env.example`:

- **Bootstrap / Admin (schema & role provisioning only):** `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`, `SUPABASE_DB_NAME`, `SUPABASE_DB_USER`, `SUPABASE_DB_PASSWORD`, `SUPABASE_DB_SSL_MODE`
- **Java Core Runtime:** `CORE_DB_HOST`, `CORE_DB_PORT`, `CORE_DB_NAME`, `CORE_DB_USER`, `CORE_DB_PASSWORD`, `CORE_DB_SSL_MODE`
- **Java Flyway Migrations:** `CORE_MIGRATION_DB_USER`, `CORE_MIGRATION_DB_PASSWORD`
- **Python AI Runtime:** `AI_DB_HOST`, `AI_DB_PORT`, `AI_DB_NAME`, `AI_DB_USER`, `AI_DB_PASSWORD`, `AI_DB_SSL_MODE`
- **Python Alembic Migrations:** `AI_MIGRATION_DB_USER`, `AI_MIGRATION_DB_PASSWORD`

`frontend/.env.local` contains **no** database or server-side credentials.

---

## 4. Supabase Connection Mode & SSL

- **Endpoint:** `aws-0-ap-southeast-1.pooler.supabase.com:5432` (**Supavisor Session Pooler**).
- **Why Session Pooler (port `5432`) instead of Transaction Pooler (port `6543`):**
  - Flyway advisory locks and Alembic transactional DDL/session `search_path` require session-level behavior that Supavisor's transaction pooler (`6543`) does not support reliably.
  - The direct database host (`db.<project_ref>.supabase.co`) is IPv6-only on Supabase free plans and fails DNS/routing on IPv4-only Windows networks.
- **Supavisor Username Format:** Custom PostgreSQL roles connect through Supavisor using `<role_name>.<project_ref>`.
- **SSL Mode:** `require` (encrypted TLS transport). Production deployments may configure `verify-full` with `SUPABASE_DB_SSL_ROOT_CERT` / `AI_DB_SSL_ROOT_CERT`.

---

## 5. `pgvector` Extension Location

- The `vector` extension (`0.8.2`) is installed in Supabase's **`extensions`** schema (`extensions.vector`), **not** `public`.
- Both runtime and migration sessions include `extensions` in `search_path` (`core_schema, extensions` for Core; `ai_schema, extensions` for AI), and AI migrations may explicitly qualify `extensions.vector(...)` when defining vector columns.
- Do not attempt to move or reinstall `vector` into `public`.

---

## 6. Java Backend — Flyway Configuration

Configured in `backend/core/pom.xml` (`spring-boot-starter-flyway` + `flyway-database-postgresql`, Flyway `12.11.0`) and `backend/core/src/main/resources/application.yml`:

- **Runtime `spring.datasource`:** Connects as `CORE_DB_USER` (`researchmate_core_user.<ref>`) with `options=-c%20search_path%3Dcore_schema,extensions` and `prepareThreshold=0`.
- **Flyway `spring.flyway`:**
  - Uses dedicated `CORE_MIGRATION_DB_USER` / `CORE_MIGRATION_DB_PASSWORD` (`researchmate_core_migrator.<ref>`).
  - `schemas: core_schema`, `default-schema: core_schema`, `table: flyway_schema_history`.
  - `locations: classpath:db/migration`.
  - `create-schemas: false` (schemas are pre-provisioned with explicit least-privilege ownership).
- **Initial Migration:** `backend/core/src/main/resources/db/migration/V1__initial_core_schema.sql` (sets schema comment metadata only; zero application tables created).

### Executing & Checking Java Migrations

From `backend/core/`:

```powershell
# Flyway runs automatically on Spring Boot startup
.\mvnw.cmd spring-boot:run

# Verify migration history via Actuator (dev profile)
Invoke-RestMethod http://localhost:8080/actuator/flyway
```

---

## 7. Python Backend — Alembic Configuration

Configured in `backend/ai/alembic.ini`, `backend/ai/alembic/env.py`, and `backend/ai/app/core/database.py`:

- **Shared Engine Factory:** `build_async_engine(settings, use_migration_credentials=...)` in `app/core/database.py` serves both FastAPI runtime (`AI_DB_USER`) and Alembic (`AI_MIGRATION_DB_USER` with `NullPool`), enforcing `search_path = ai_schema, extensions` and SSL configuration.
- **Schema Isolation:** `Base.metadata` uses `MetaData(schema="ai_schema")`. `alembic/env.py` configures `version_table_schema="ai_schema"`, `include_schemas=True`, and an `include_name` filter rejecting any schema other than `ai_schema`.
- **Initial Revision:** `backend/ai/alembic/versions/001_initial_ai_schema.py` (sets schema comment metadata only; zero application tables created).

### Executing & Checking Python Migrations

From `backend/ai/` with `.venv` activated:

```powershell
# Check migration history and current revision
alembic history
alembic current

# Apply migrations to head
alembic upgrade head
```

---

## 8. Security Considerations & Known Limitations

- **Supabase Free-Tier Pool Limits:** Keep HikariCP (`maximum-pool-size: 5`) and SQLAlchemy (`pool_size: 5`, `max_overflow: 5`) bounded.
- **Supavisor Prepared Statements:** Spring Boot JDBC uses `prepareThreshold=0`; `asyncpg` uses Session Pooler (`5432`).
- **Bootstrap Credentials:** `SUPABASE_DB_*` (`postgres.<ref>`) should only be used for administrative bootstrapping (creating schemas/roles), never as permanent application runtime credentials.
- **No Application Tables Yet:** Only `core_schema.flyway_schema_history` and `ai_schema.alembic_version` exist after Phase 06. Application tables will be added incrementally in future migration phases (`V2+` and `002+`).
