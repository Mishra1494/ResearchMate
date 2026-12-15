# Prompt 04 – Set Up Next.js Frontend for ResearchMate

**Date:** 2026-12-12  
**Prompt Completion:** ~95% (All implementation, ESLint, TypeScript, and Next.js production build verified; live Chrome browser check blocked on missing `DevToolsActivePort`)  
**Project Milestone:** Frontend foundation (`frontend/`) initialized, configured, linted, and production-built.

---

## 1. Prompt Requirements & Scope

- **Assigned Scope:** Next.js frontend initialization and foundational configuration ONLY inside `frontend/`.
- **Explicit Exclusions:** Do not modify `backend/core/`, `backend/ai/`, `infrastructure/`, `scripts/`, database configurations, Docker Compose, or unrelated documentation; do not implement authentication, PDF uploading, RAG, literature reviews, or full dashboard UI yet.
- **Required Deliverables:**
  1. Inspect installed Node.js and npm versions on Windows plus existing backend implementations and docs.
  2. Initialize Next.js (App Router, React, TypeScript, Tailwind CSS, ESLint, npm, `src/`, `@/*` alias) in `frontend/`.
  3. Install core/API/form/icon dependencies (`axios`, `@tanstack/react-query`, `zustand`, `react-hook-form`, `zod`, `@hookform/resolvers`, `lucide-react`).
  4. Configure `frontend/.env.example` targeting Java Core Backend (`http://localhost:8080/api/v1`) without secrets or Python AI URLs.
  5. Implement centralized Axios client (`src/lib/api/`), standardized `ApiResponse`/`ApiErrorResponse`/`ApiException` types, correlation `X-Request-ID`, cookie-session + SSE readiness, and TanStack `QueryProvider`.
  6. Build minimal responsive ResearchMate landing page (`src/app/page.tsx`) plus `layout.tsx`, `loading.tsx`, `error.tsx`, `not-found.tsx`, and `frontend/README.md`.
  7. Run ESLint, production build, and live browser verification at `http://localhost:3000`.

---

## 2. Completion Breakdown

| Task Item | Status | Completion |
|---|---|---:|
| Repository, backends & Node.js/npm inspection | Completed | 100% |
| Next.js App Router + TypeScript + Tailwind + ESLint initialization (`frontend/`) | Completed | 100% |
| Dependency installation (`axios`, TanStack Query, Zustand, RHF, Zod, Lucide) | Completed | 100% |
| `.env.example`, `.gitignore` (`!.env.example`), & centralized `src/config/env.ts` | Completed | 100% |
| Centralized Axios client, `X-Request-ID`, `ApiException`, & `createSseUrl` | Completed | 100% |
| Single-instance TanStack `QueryProvider` integrated into `layout.tsx` | Completed | 100% |
| Responsive landing page, `BrandMark`, `loading.tsx`, `error.tsx`, `not-found.tsx`, `README.md` | Completed | 100% |
| `npm run lint`, `npm run typecheck`, & `npm run build` | Completed | 100% |
| Live Chrome verification at `http://localhost:3000` | Blocked (Chrome DevTools) | 0% (`npm run dev` started cleanly; Chrome remote debugging unavailable) |

---

## 3. Environment & Dependency Versions

- **Node.js:** `v24.13.1` (`C:\Program Files\nodejs\node.exe`)
- **npm:** `11.8.0` (`C:\Program Files\nodejs\npm.ps1`)
- **Core Stack (`package.json`):**
  - `next`: `16.5.1` (App Router, Turbopack, `cacheComponents: true`, `partialPrefetching: true`)
  - `react` / `react-dom`: `19.3.1`
  - `typescript`: `^5` (`strict: true`)
  - `tailwindcss` / `@tailwindcss/turbopack`: `4.3.3`
  - `eslint` (`^10`), `eslint-config-next` (`16.5.1`)
- **Added Libraries:**
  - `axios` (`^1.22.0`)
  - `@tanstack/react-query` (`^5.108.7`)
  - `zustand` (`^5.1.0`)
  - `react-hook-form` (`^7.93.0`)
  - `zod` (`^4.6.7`)
  - `@hookform/resolvers` (`^7.0.15`)
  - `lucide-react` (`^1.91.0`)

---

## 4. Implementation Details & Files Created

### Root Frontend Configuration
- `frontend/package.json` & `frontend/package-lock.json` — Added `"typecheck": "tsc --noEmit"` alongside `dev`, `build`, `start`, `lint`.
- `frontend/tsconfig.json` — Strict TypeScript (`strict: true`) with `@/*` -> `./src/*`.
- `frontend/next.config.ts`, `frontend/eslint.config.mjs`, `frontend/AGENTS.md` (Next.js 16 default).
- `frontend/.gitignore` — Added `!.env.example` below `.env*` so `.env.local` remains ignored while `.env.example` is tracked.
- `frontend/.env.example`:
  - `NEXT_PUBLIC_APP_NAME=ResearchMate`
  - `NEXT_PUBLIC_APP_ENV=development`
  - `NEXT_PUBLIC_API_BASE_URL=http://localhost:8080/api/v1`
- `frontend/README.md` — Documents Node/Next/React stack, folder structure, installation, env vars, scripts, and API architecture.

### Source Modules (`frontend/src/`)
- `frontend/src/config/env.ts` — Centralized public config (`appName`, `appEnv`, `apiBaseUrl`).
- `frontend/src/lib/constants/app.ts` — `APP_NAME`, `APP_TAGLINE`, `API_TIMEOUT_MS` (`15000`), `REQUEST_ID_HEADER` (`X-Request-ID`).
- `frontend/src/types/api.types.ts` — `ApiErrorDetail`, `ApiResponse<T>`, `ApiErrorResponse`, `PaginationMeta`, `PaginatedData<T>`, and `ApiException` aligned with `docs/api-contracts/02-frontend-core-api.md` and `03-api-error-handling.md`.
- `frontend/src/lib/api/error.ts` — `toApiException()` normalizing Axios/backend `ApiErrorResponse`, timeouts (`ECONNABORTED`), and network errors.
- `frontend/src/lib/api/client.ts` & `index.ts` — Centralized `apiClient` (`withCredentials: true`, JSON headers, `X-Request-ID` request interceptor, `toApiException` response interceptor), `apiRequest<T>()`, and `createSseUrl(path)`.
- `frontend/src/providers/QueryProvider.tsx` — Client component instantiating a single `QueryClient` via `useState`.
- `frontend/src/components/common/BrandMark.tsx` — Shared ResearchMate brand mark using Lucide `BookOpenCheck`.
- `frontend/src/app/layout.tsx`, `globals.css`, `loading.tsx`, `error.tsx`, `not-found.tsx`, `page.tsx` — Root layout wrapped with `QueryProvider`, Geist fonts, loading/error/404 boundaries, and responsive Server Component landing page highlighting Shared Paper Library, Hybrid RAG & Citations, and Literature Synthesis.

---

## 5. Run, Lint & Build Commands

From `E:\ReasearchMATEParent\ResearchMate\frontend`:

```powershell
npm install
npm run dev
npm run lint
npm run typecheck
npm run build
```

---

## 6. Verification Results

- **`npm run lint`:** Passed (`0` errors, `0` warnings).
- **`npm run typecheck`:** Passed (`tsc --noEmit`, `0` errors).
- **`npm run build`:** Passed (`next build` with Turbopack compiled in `8.1s`, TypeScript in `5.6s`, prerendered `/` and `/_not-found` in `426ms`).
- **`npm run dev` + Browser Verification:**
  - `npm run dev` started cleanly on `http://localhost:3000` (`Ready in 926ms`).
  - Delegated browser check failed to connect to Chrome (`Could not find DevToolsActivePort for chrome at C:\Users\rosha\AppData\Local\Google\Chrome\User Data\DevToolsActivePort`).
  - Dev server stopped cleanly after the check.
- **Isolation Check:** `git status --short` confirmed no backend, docs, `.agent/`, `infrastructure/`, or root files were altered during Prompt 04.

---

## 7. Remaining Manual / Next Steps

- Enable Chrome remote debugging (`chrome://inspect/#remote-debugging`) if automated browser checks are needed, or open `http://localhost:3000` manually while running `npm run dev`.
- Next engineering milestones: Docker Compose supporting services (`PostgreSQL + pgvector`, `Redis`, `MinIO`), `core_schema` + `ai_schema` migrations, and Phase 1 feature modules (Auth, Workspaces, Paper Upload).
