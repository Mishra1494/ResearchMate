# ResearchMate – Agent Prompt & Implementation Tracker

This directory records every major AI-assisted prompt executed in the **ResearchMate** repository, its scope, completion percentage, exact files created/modified, technical decisions, verification results, and overall project readiness.

---

## 1. Prompt Execution Log

| # | Prompt / Task | Date | Prompt Completion | Details |
|---|---|---|---|---|
| 01 | Project Walkthrough & Documentation Gap Alignment | 2026-12-10 | 100% | [01-project-understanding-and-doc-alignment.md](prompts/01-project-understanding-and-doc-alignment.md) |
| 02 | Set Up Java and Spring Boot Core Backend (`backend/core/`) | 2026-12-10 | 100% | [02-java-springboot-core-setup.md](prompts/02-java-springboot-core-setup.md) |
| 03 | Set Up Python and FastAPI AI Backend (`python initial command`) | 2026-12-12 | 100% | [03-python-initial-command.md](prompts/03-python-initial-command.md) |
| 04 | Set Up Next.js Frontend (`frontend/`) | 2026-12-12 | ~95% (Chrome check blocked) | [04-nextjs-frontend-setup.md](prompts/04-nextjs-frontend-setup.md) |

---

## 2. Overall ResearchMate Project Completion Status

| Component / Area | Directory / Scope | Status | Progress | Notes |
|---|---|---|---|---|
| System Architecture, DB Design & API Contracts | `docs/` | Completed & Aligned | 100% | 12 Markdown specs + 1 architecture diagram aligned |
| Core Backend – Base Spring Boot Setup | `backend/core/` | Completed & Verified | ~15% of full Core Backend | Base app, `application.yml`, correlation ID filter, standard response/error framework, `/api/v1/health`, Actuator, 4 passing tests |
| Core Backend – Database & Business Modules | `backend/core/` (`core_schema`) | Not Started | 0% | Flyway migrations (27 tables), Auth/OAuth, Workspaces, Papers/MinIO, Chat/SSE, Literature Reviews, Job Orchestration, Resilience4j |
| AI Backend – Base FastAPI Setup | `backend/ai/` | Completed & Verified | ~15% of full AI Backend | FastAPI app factory, Pydantic Settings, `X-Request-ID` logging/middleware, exception handlers, `/api/v1/health`, `/health`, `/docs`, 5 passing tests, Ruff clean |
| AI Backend – Database, Celery & RAG Pipeline | `backend/ai/` (`ai_schema`) | Not Started | 0% | Alembic migrations (15 tables), Redis/Celery workers, MinIO client, PDF parsing, chunking, embeddings (`pgvector`), hybrid search + rerank, literature review & graph |
| Frontend – Base Next.js Setup | `frontend/` | Built & Linted | ~15% of full Frontend | Next.js 16.5.1 + React 19 + TS + Tailwind v4, Axios client + `X-Request-ID`, `ApiException`, TanStack `QueryProvider`, landing/error/404 pages (`lint`/`typecheck`/`build` pass; live Chrome check pending remote debugging) |
| Frontend – Feature UI & Backend Integration | `frontend/` | Not Started | 0% | Auth UI, workspace dashboard, PDF viewer/upload, AI chat + citations, SSE streaming, literature review UI |
| Infrastructure & DevOps | `infrastructure/`, `docker-compose.yml`, `.env*` | Not Started | 0% | PostgreSQL + `pgvector`, Redis, MinIO, OpenTelemetry/Prometheus/Grafana |
| Automation & Helper Scripts | `scripts/` | Not Started | 0% | Database, development, setup, and testing scripts |

---

## 3. Conventions for Future Prompt Entries

When completing a new prompt in this repository, add a new numbered file under `.agent/prompts/` (e.g., `03-<task-slug>.md`) and update the table + overall project completion status above with:
- Prompt goal, requirements, and explicit exclusions.
- Completion percentage against the prompt's acceptance criteria.
- Exact files created, modified, or removed.
- Architectural/dependency decisions and observed build/test/runtime verification output.
- Remaining manual setup or next recommended milestone.
