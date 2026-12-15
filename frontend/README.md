# ResearchMate Frontend

The **ResearchMate Frontend** is the web application for ResearchMate, an AI-powered research paper assistant built with **Next.js (App Router)**, **React**, **TypeScript**, and **Tailwind CSS**.

It communicates exclusively with the **Java Spring Boot Core Backend** (`/api/v1`) and never calls the internal Python AI service directly.

---

## Technology Stack

| Layer | Technology / Version |
|---|---|
| Node.js | `v24.13.1` (LTS), npm `11.8.0` |
| Framework | Next.js `16.5.1` (App Router, `src/` directory, `@/*` alias) |
| UI Runtime | React `19.3.1`, TypeScript `^5` (strict mode) |
| Styling & Icons | Tailwind CSS `4.3.3`, Lucide React `^1.91.0` |
| Server State & HTTP | TanStack Query `^5.108.7`, Axios `^1.22.0` |
| Client State & Forms | Zustand `^5.1.0`, React Hook Form `^7.93.0`, Zod `^4.6.7`, `@hookform/resolvers` `^7.0.15` |
| Linting | ESLint `^10` (`eslint-config-next` `16.5.1`) |

---

## Folder Structure

```text
frontend/
├── public/
├── src/
│   ├── app/
│   │   ├── layout.tsx          # Root layout + QueryProvider + Geist fonts
│   │   ├── page.tsx            # Initial ResearchMate landing page
│   │   ├── globals.css         # Tailwind CSS v4 entry
│   │   ├── loading.tsx         # Route loading fallback
│   │   ├── error.tsx           # Client error boundary
│   │   └── not-found.tsx       # 404 fallback page
│   ├── components/
│   │   └── common/
│   │       └── BrandMark.tsx   # Shared ResearchMate brand header mark
│   ├── config/
│   │   └── env.ts              # Centralized public environment config
│   ├── lib/
│   │   ├── api/
│   │   │   ├── client.ts       # Centralized Axios instance + X-Request-ID + SSE helper
│   │   │   ├── error.ts        # Normalized ApiException parser
│   │   │   └── index.ts
│   │   └── constants/
│   │       └── app.ts          # App metadata & API timeout constants
│   ├── providers/
│   │   └── QueryProvider.tsx   # Single-instance TanStack QueryClient provider
│   └── types/
│       └── api.types.ts        # Standard ApiResponse, ApiErrorResponse, ApiException
├── .env.example
├── .gitignore
├── eslint.config.mjs
├── next.config.ts
├── package.json
├── tsconfig.json
└── README.md
```

Feature modules (`src/features/auth`, `workspace`, `papers`, `chat`, `literature-review`) and custom hooks (`src/hooks`) will be added as each feature milestone is implemented.

---

## Dependency Installation

From `frontend/`:

```powershell
npm install
```

---

## Environment Configuration

Copy `.env.example` to `.env.local` for local customization (never commit `.env.local` or secrets):

```env
NEXT_PUBLIC_APP_NAME=ResearchMate
NEXT_PUBLIC_APP_ENV=development
NEXT_PUBLIC_API_BASE_URL=http://localhost:8080/api/v1
```

- Only public configuration belongs in `NEXT_PUBLIC_` variables.
- Never place internal AI URLs, service tokens, database credentials, or LLM keys in frontend environment variables.

---

## Running Locally & Building

From `frontend/`:

```powershell
# Start development server (http://localhost:3000)
npm run dev

# Run ESLint
npm run lint

# Run TypeScript type checking
npm run typecheck

# Build for production
npm run build

# Start production server after build
npm run start
```

---

## API Communication Architecture

- **Single Backend Boundary:** All requests go through `apiClient` in `src/lib/api/client.ts` targeting `NEXT_PUBLIC_API_BASE_URL` (Java Spring Boot).
- **Cookie-Based Sessions:** `withCredentials: true` is enabled on `apiClient` so future authentication uses HTTP-only secure cookies managed by Spring Boot rather than storing tokens in `localStorage`.
- **Request Correlation:** Every outgoing request attaches an `X-Request-ID` header (`crypto.randomUUID()`) matching the Core and AI backend correlation middleware.
- **Standardized Errors:** Failed responses matching `ApiErrorResponse` (`success`, `data`, `error`, `request_id`, `timestamp`) and network/timeout errors are normalized into typed `ApiException` instances via `toApiException`.
- **SSE Readiness:** `createSseUrl(path)` constructs streaming URLs against `NEXT_PUBLIC_API_BASE_URL` for future workspace events and chat token streaming.
