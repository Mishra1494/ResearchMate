# Prompt 01 – Project Understanding & Documentation Gap Alignment

**Date:** 2026-12-10  
**Prompt Completion:** 100%  
**Overall Project Impact:** Established a consistent, verified specification baseline across `docs/` before writing any application code.

---

## 1. Prompt Summary & Scope

1. **Initial Prompt:** Act as a senior software developer, inspect the entire `ResearchMate` repository, and walk through all documentation step by step (`docs/Readme.md`, `docs/architecture/`, `docs/database-design/`, `docs/api-contracts/`).
2. **Follow-up Prompt:** *"correct the gap first"* — fix the 6 documentation inconsistencies identified during the senior review before beginning implementation.

---

## 2. Completion Breakdown

| Requirement | Status | Details |
|---|---|---|
| Full repository & docs inspection | Completed | Read root files, empty scaffold directories, 12 Markdown specs, and `01-High-level-daigram.png` |
| Fix endpoint naming & JSON casing drift | Completed | Aligned workflow docs (`02`, `03`, `04`, `05`) to canonical `docs/api-contracts/` paths and `snake_case` JSON |
| Standardize error response envelope | Completed | Added `error.retryable` & `timestamp` to `01-core-ai-service-api.md` and `02-frontend-core-api.md`; completed truncated ending of `03-api-error-handling.md` |
| Clarify browser authentication mechanism | Completed | Standardized on HTTP-only, `Secure` session/refresh cookies with CSRF protection in `01-high-level-system-architecture.md` and `05-service-communication.md` |
| Tighten workspace-scoped retrieval rule | Completed | Clarified in `01-core-ai-service-api.md` and `02-ai-database-design.md` that Java resolves authorized `paper_ids` from `core_schema.workspace_papers` and Python rejects empty scopes |
| Add embedding dimension pre-migration gate | Completed | Clarified `VECTOR(1536)` placeholder and added pre-migration checklist in `02-ai-database-design.md` |
| Clarify internal callback ownership & docs index | Completed | Marked `POST /internal/v1/ai-jobs/events` as Java-owned in `01-core-ai-service-api.md` and `05-service-communication.md`; updated `docs/Readme.md` |

---

## 3. Files Modified

- `docs/Readme.md` — Updated Sections 3 & 4 from "Planned documentation" to completed contract/DB tables; fixed directory tree formatting.
- `docs/architecture/01-high-level-system-architecture.md` — Clarified HTTP-only secure cookie + CSRF authentication.
- `docs/architecture/02-pdf-upload-workflow.md` — Aligned upload endpoints (`POST /api/v1/workspaces/{workspace_id}/papers`, `POST /api/v1/papers/{paper_id}/files/{paper_file_id}/complete-upload`, `GET /api/v1/papers/{paper_id}/processing-status`) and ingestion job payloads.
- `docs/architecture/03-rag-query-workflow.md` — Aligned chat/RAG endpoints (`POST /api/v1/conversations/{conversation_id}/messages`, `POST /internal/v1/queries`, `/stream`) and `snake_case` citation/query JSON examples.
- `docs/architecture/04-literature-review-workflow.md` — Aligned review endpoints (`POST /api/v1/workspaces/{workspace_id}/literature-reviews`, `/status`, `/result`, `/internal/v1/literature-reviews/jobs`) and `snake_case` JSON examples.
- `docs/architecture/05-service-communication.md` — Aligned endpoint tables, internal RAG request JSON, SSE diagram, cookie-based auth, and callback owner (`Java Core`).
- `docs/database-design/02-ai-database-design.md` — Added embedding model/dimension pre-migration gate (`§6.2`) and explicit workspace-scope enforcement rules (`§14.2`).
- `docs/api-contracts/01-core-ai-service-api.md` — Updated `WORKSPACE` scope rules (`§6.2`), error envelope (`§9.2`), and `Owner` column in endpoint summary (`§14`).
- `docs/api-contracts/02-frontend-core-api.md` — Added `error.retryable` and `timestamp` to error envelope (`§15`).
- `docs/api-contracts/03-api-error-handling.md` — Completed truncated final bullet and added closing document status/next-step footer.

---

## 4. Verification

- Ran a recursive `Select-String` scan across `docs/**/*.md` confirming **0 remaining occurrences** of legacy endpoints (`/upload-init`, `/papers/{paperId}/confirm`, `/chat/query`, `/rag/query`), stale `camelCase` keys (`workspaceId`, `paperIds`, `reviewId`, `chunkId`, `pageNumber`), or frontend `Authorization: Bearer <access_token>` examples.
