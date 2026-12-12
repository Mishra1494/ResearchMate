# Frontend–Core Backend API Contract

**File:** `docs/api-contracts/02-frontend-core-api.md`  
**Project:** ResearchMate – AI Research Paper Assistant  
**Status:** Proposed API Contract  
**Version:** 1.0

---

## 1. Purpose

This document defines the API contract between the ResearchMate frontend and Core Backend.

The two services are:

- **Frontend:** Next.js, React, TypeScript
- **Core Backend:** Java Spring Boot

The frontend uses these APIs to interact with application features, including:

- User registration and authentication.
- Google OAuth authentication.
- Workspace creation and management.
- Workspace member management.
- Research paper management.
- PDF uploads.
- Conversations and AI chat.
- Literature review generation.
- Processing job tracking.
- User preferences and usage information.

The Core Backend acts as the central application API and communicates with the internal Python AI service whenever AI processing is required.

## 2. Architecture

```mermaid
flowchart TD
    A[Next.js Frontend] -->|HTTPS REST APIs| B[Spring Boot Core Backend]

    B --> C[(PostgreSQL - Core Schema)]
    B --> D[(Redis)]
    B --> E[MinIO Object Storage]

    B -->|Internal REST APIs| F[Python FastAPI AI Service]

    F --> G[(PostgreSQL - AI Schema)]
    F --> H[AI Workers]

    E -->|Presigned Upload / Download| A
```

### Responsibilities

| Frontend | Core Backend |
|---|---|
| Display UI | Business logic |
| Form validation | Request validation |
| Manage UI state | Authentication |
| Display paper library | Paper metadata management |
| Upload PDF using presigned URL | Generate upload URL |
| Display ingestion status | Track processing jobs |
| Display chat responses | Orchestrate AI queries |
| Display citations | Validate and persist citations |
| Display literature reviews | Manage review records |

**Important:** Frontend validation improves user experience, but Java must independently validate every request and permission.

---

## 3. API Design Standards

### 3.1 Base URL

Development:

```text
http://localhost:8080/api/v1
```

Production:

```text
https://api.researchmate.com/api/v1
```

All frontend-facing endpoints use the `/api/v1` prefix.

### 3.2 HTTP Methods

| Method | Purpose |
|---|---|
| GET | Retrieve resources |
| POST | Create resources or execute operations |
| PUT | Replace a resource |
| PATCH | Partially update a resource |
| DELETE | Delete or remove a resource |

### 3.3 Common Headers

```http
Content-Type: application/json
Accept: application/json
X-Request-ID: <uuid>
```

Authentication is handled through secure session cookies, as described in Section 4.

For multipart uploads, the browser must set the multipart content type and boundary automatically.

### 3.4 Data Conventions

- IDs: UUID strings.
- Timestamps: ISO 8601 UTC.
- Request and response format: JSON unless specified otherwise.
- Pagination: Cursor-based for large collections.
- API versioning: URL-based.
- File uploads: Direct to object storage using presigned URLs.

Example UUID:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000"
}
```

---

## 4. Authentication APIs

Authentication supports both:

1. Email and password.
2. Google OAuth.

A single canonical user account can have multiple linked authentication identities.

### 4.1 Register User

**Endpoint**

```http
POST /auth/register
```

**Request**

```json
{
  "name": "Raunak Mishra",
  "email": "user@example.com",
  "password": "StrongPassword123"
}
```

**Response – 201 Created**

```json
{
  "success": true,
  "data": {
    "user": {
      "id": "uuid",
      "name": "Raunak Mishra",
      "email": "user@example.com",
      "email_verified": false
    }
  },
  "error": null,
  "request_id": "uuid"
}
```

### 4.2 Login

**Endpoint**

```http
POST /auth/login
```

**Request**

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123"
}
```

**Response – 200 OK**

```json
{
  "success": true,
  "data": {
    "user": {
      "id": "uuid",
      "name": "Raunak Mishra",
      "email": "user@example.com"
    }
  },
  "error": null,
  "request_id": "uuid"
}
```

The backend sets an HTTP-only secure session or refresh-token cookie.

The frontend does not receive or store a long-lived refresh token in local storage.

### 4.3 Google OAuth

**Endpoint**

```http
GET /auth/oauth/google
```

The browser is redirected to Google's OAuth authorization flow.

After successful authentication, the backend processes the OAuth callback and establishes the application session.

**Callback endpoint**

```http
GET /auth/oauth/google/callback
```

The callback is handled by Java, not by frontend code.

### 4.4 Get Current User

**Endpoint**

```http
GET /auth/me
```

**Response**

```json
{
  "success": true,
  "data": {
    "user": {
      "id": "uuid",
      "name": "Raunak Mishra",
      "email": "user@example.com",
      "profile_image": null,
      "email_verified": true,
      "created_at": "2026-12-10T08:00:00Z"
    }
  },
  "error": null,
  "request_id": "uuid"
}
```

### 4.5 Refresh Session

**Endpoint**

```http
POST /auth/refresh
```

Uses the secure refresh cookie to issue a new session/access credential according to the selected authentication implementation.

**Response**

```json
{
  "success": true,
  "data": {
    "authenticated": true
  },
  "error": null,
  "request_id": "uuid"
}
```

### 4.6 Logout

**Endpoint**

```http
POST /auth/logout
```

Revokes the current session and clears its cookies.

**Response**

```json
{
  "success": true,
  "data": {
    "message": "Logged out successfully."
  },
  "error": null,
  "request_id": "uuid"
}
```

### 4.7 Authentication Security Rules

- Use HTTP-only cookies for sensitive session credentials.
- Set `Secure` in production.
- Set an appropriate `SameSite` policy.
- Protect cookie-authenticated state-changing requests against CSRF.
- Validate OAuth state and nonce.
- Use PKCE where applicable.
- Never expose service tokens or refresh tokens to JavaScript.
- Apply rate limiting to login and registration endpoints.
- Normalize email addresses before enforcing uniqueness.

---

## 5. User APIs

### 5.1 Get User Profile

```http
GET /users/me
```

**Response**

```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "name": "Raunak Mishra",
    "email": "user@example.com",
    "profile_image": null,
    "created_at": "2026-12-10T08:00:00Z"
  },
  "error": null,
  "request_id": "uuid"
}
```

### 5.2 Update User Profile

```http
PATCH /users/me
```

**Request**

```json
{
  "name": "Raunak Mishra",
  "profile_image": "https://example.com/profile.png"
}
```

**Response**

```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "name": "Raunak Mishra",
    "profile_image": "https://example.com/profile.png"
  },
  "error": null,
  "request_id": "uuid"
}
```

---

## 6. Workspace APIs

ResearchMate uses workspace-based collaboration.

Papers are shared resources associated with workspaces through `workspace_papers`. Conversations belong to a workspace.

### 6.1 Create Workspace

```http
POST /workspaces
```

**Request**

```json
{
  "name": "LLM Research",
  "description": "Research on large language models"
}
```

**Response – 201 Created**

```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "name": "LLM Research",
    "description": "Research on large language models",
    "created_by": "uuid",
    "role": "OWNER",
    "created_at": "2026-12-10T08:00:00Z"
  },
  "error": null,
  "request_id": "uuid"
}
```

### 6.2 List Workspaces

```http
GET /workspaces?limit=20&cursor=
```

**Response**

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "uuid",
        "name": "LLM Research",
        "description": "Research on large language models",
        "role": "OWNER",
        "created_at": "2026-12-10T08:00:00Z"
      }
    ],
    "pagination": {
      "next_cursor": null,
      "has_more": false
    }
  },
  "error": null,
  "request_id": "uuid"
}
```

### 6.3 Get Workspace Details

```http
GET /workspaces/{workspace_id}
```

### 6.4 Update Workspace

```http
PATCH /workspaces/{workspace_id}
```

**Request**

```json
{
  "name": "Advanced LLM Research",
  "description": "Research on LLM inference and optimization"
}
```

### 6.5 Delete Workspace

```http
DELETE /workspaces/{workspace_id}
```

Deletion must follow the workspace retention and cleanup policy. Do not immediately delete globally shared papers that are associated with other workspaces.

---

## 7. Workspace Member APIs

### 7.1 List Members

```http
GET /workspaces/{workspace_id}/members
```

### 7.2 Invite Member

```http
POST /workspaces/{workspace_id}/invitations
```

**Request**

```json
{
  "email": "researcher@example.com",
  "role": "EDITOR"
}
```

**Response – 201 Created**

```json
{
  "success": true,
  "data": {
    "invitation_id": "uuid",
    "email": "researcher@example.com",
    "role": "EDITOR",
    "status": "PENDING",
    "expires_at": "2026-12-17T08:00:00Z"
  },
  "error": null,
  "request_id": "uuid"
}
```

### 7.3 Accept Invitation

```http
POST /invitations/{token}/accept
```

### 7.4 Update Member Role

```http
PATCH /workspaces/{workspace_id}/members/{member_id}
```

**Request**

```json
{
  "role": "VIEWER"
}
```

### 7.5 Remove Member

```http
DELETE /workspaces/{workspace_id}/members/{member_id}
```

### 7.6 Initial Role Model

| Role | Permissions |
|---|---|
| OWNER | Full workspace control |
| ADMIN | Manage members, papers and workspace settings |
| EDITOR | Upload papers, create conversations and reviews |
| VIEWER | Read papers, conversations and generated results |

The backend must enforce permissions for every operation. Hiding a frontend button is not authorization.

---

## 8. Research Paper APIs

ResearchMate maintains a shared paper library.

A paper can be associated with multiple workspaces without duplicating its metadata or PDF files.

### 8.1 List Workspace Papers

```http
GET /workspaces/{workspace_id}/papers?limit=20&cursor=
```

**Response**

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "paper-uuid",
        "title": "Energy Efficient LLM Inference",
        "abstract": "This paper investigates...",
        "doi": "10.xxxx/example",
        "publication_year": 2025,
        "authors": [
          {
            "name": "Author One"
          }
        ],
        "processing_status": "COMPLETED",
        "created_at": "2026-12-10T08:00:00Z"
      }
    ],
    "pagination": {
      "next_cursor": null,
      "has_more": false
    }
  },
  "error": null,
  "request_id": "uuid"
}
```

### 8.2 Get Paper Details

```http
GET /papers/{paper_id}
```

Java must verify that the requesting user can access the paper through an authorized workspace or other explicitly permitted sharing mechanism.

### 8.3 Add Existing Paper to Workspace

```http
POST /workspaces/{workspace_id}/papers
```

**Request**

```json
{
  "paper_id": "paper-uuid"
}
```

This creates a `workspace_papers` association. It does not duplicate the paper.

### 8.4 Upload Paper Metadata

```http
POST /workspaces/{workspace_id}/papers
```

When the user is adding a new paper, the request can contain metadata and a file-upload intent.

**Request**

```json
{
  "title": "Energy Efficient LLM Inference",
  "abstract": "Research paper abstract...",
  "doi": "10.xxxx/example",
  "publication_year": 2025,
  "authors": [
    {
      "name": "Author One"
    },
    {
      "name": "Author Two"
    }
  ],
  "file": {
    "filename": "research-paper.pdf",
    "mime_type": "application/pdf",
    "file_size_bytes": 2456789,
    "checksum_sha256": "sha256-checksum"
  }
}
```

**Response – 201 Created**

```json
{
  "success": true,
  "data": {
    "paper_id": "uuid",
    "paper_file_id": "uuid",
    "upload": {
      "upload_url": "https://storage.example.com/presigned-upload",
      "method": "PUT",
      "headers": {
        "Content-Type": "application/pdf"
      },
      "expires_at": "2026-12-10T08:15:00Z"
    },
    "upload_status": "PENDING_UPLOAD"
  },
  "error": null,
  "request_id": "uuid"
}
```

The upload URL is short-lived and must be treated as a secret.

### 8.5 Upload Confirmation

```http
POST /papers/{paper_id}/files/{paper_file_id}/complete-upload
```

**Request**

```json
{
  "upload_completed": true
}
```

**Response**

```json
{
  "success": true,
  "data": {
    "paper_id": "uuid",
    "paper_file_id": "uuid",
    "upload_status": "UPLOADED",
    "processing_status": "QUEUED"
  },
  "error": null,
  "request_id": "uuid"
}
```

Java verifies the uploaded object, its size, checksum and file type before triggering Python ingestion.

### 8.6 Get Paper Processing Status

```http
GET /papers/{paper_id}/processing-status
```

**Response**

```json
{
  "success": true,
  "data": {
    "paper_id": "uuid",
    "paper_file_id": "uuid",
    "status": "PROCESSING",
    "progress": 65,
    "current_stage": "GENERATING_EMBEDDINGS",
    "error": null
  },
  "error": null,
  "request_id": "uuid"
}
```

### 8.7 Remove Paper from Workspace

```http
DELETE /workspaces/{workspace_id}/papers/{paper_id}
```

This removes the workspace association only.

It must not delete a shared paper or its file when other workspaces still reference it.

### 8.8 Delete Paper

```http
DELETE /papers/{paper_id}
```

This is a separate, restricted operation. It should be available only when the applicable ownership, sharing and retention rules permit global deletion.

---

## 9. Conversation APIs

All conversations belong to a workspace.

Workspace members with the appropriate permissions can access shared conversation history.

### 9.1 Create Conversation

```http
POST /workspaces/{workspace_id}/conversations
```

**Request**

```json
{
  "title": "LLM Energy Efficiency Discussion"
}
```

**Response – 201 Created**

```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "workspace_id": "uuid",
    "title": "LLM Energy Efficiency Discussion",
    "created_by": "uuid",
    "created_at": "2026-12-10T08:00:00Z"
  },
  "error": null,
  "request_id": "uuid"
}
```

### 9.2 List Conversations

```http
GET /workspaces/{workspace_id}/conversations?limit=20&cursor=
```

### 9.3 Get Conversation

```http
GET /conversations/{conversation_id}
```

### 9.4 Get Conversation Messages

```http
GET /conversations/{conversation_id}/messages?limit=50&cursor=
```

**Response**

```json
{
  "success": true,
  "data": {
    "items": [
      {
        "id": "uuid",
        "role": "USER",
        "content": "Compare these two papers.",
        "status": "COMPLETED",
        "created_at": "2026-12-10T08:00:00Z"
      },
      {
        "id": "uuid",
        "role": "ASSISTANT",
        "content": "The two papers differ in...",
        "status": "COMPLETED",
        "citations": [
          {
            "citation_number": 1,
            "paper_id": "uuid",
            "paper_file_id": "uuid",
            "source_chunk_id": "uuid",
            "paper_title": "Energy Efficient LLM Inference",
            "page_number": 5,
            "evidence_text": "..."
          }
        ],
        "created_at": "2026-12-10T08:01:00Z"
      }
    ],
    "pagination": {
      "next_cursor": null,
      "has_more": false
    }
  },
  "error": null,
  "request_id": "uuid"
}
```

### 9.5 Send Chat Message

```http
POST /conversations/{conversation_id}/messages
```

**Request**

```json
{
  "content": "Compare the methodologies used in these papers.",
  "scope": {
    "type": "SELECTED_PAPERS",
    "paper_ids": [
      "paper-uuid-1",
      "paper-uuid-2"
    ]
  }
}
```

**Response – 202 Accepted**

```json
{
  "success": true,
  "data": {
    "user_message": {
      "id": "uuid",
      "status": "COMPLETED"
    },
    "assistant_message": {
      "id": "uuid",
      "status": "PENDING"
    },
    "query_id": "uuid"
  },
  "error": null,
  "request_id": "uuid"
}
```

The Core Backend:

1. Validates workspace membership.
2. Validates conversation access.
3. Validates paper scope.
4. Saves the user message.
5. Creates an assistant message with `PENDING` status.
6. Calls the AI service.
7. Stores the answer and citations.
8. Updates the assistant message to `COMPLETED` or `FAILED`.

### 9.6 Get Message Status

```http
GET /messages/{message_id}/status
```

**Response**

```json
{
  "success": true,
  "data": {
    "message_id": "uuid",
    "status": "COMPLETED",
    "error": null
  },
  "error": null,
  "request_id": "uuid"
}
```

### 9.7 Regenerate Assistant Response

```http
POST /messages/{message_id}/regenerate
```

**Request**

```json
{
  "temperature": 0.2
}
```

Regeneration should create a new assistant message linked to the original message through the conversation's message relationship model. It should not silently overwrite the previous answer.

### 9.8 Submit Message Feedback

```http
POST /messages/{message_id}/feedback
```

**Request**

```json
{
  "rating": "POSITIVE",
  "comment": "The citations were helpful."
}
```

### 9.9 Delete Conversation

```http
DELETE /conversations/{conversation_id}
```

Workspace permissions determine who can archive or delete a shared conversation.

---

## 10. Literature Review APIs

### 10.1 Create Literature Review

```http
POST /workspaces/{workspace_id}/literature-reviews
```

**Request**

```json
{
  "title": "Energy Efficiency in Large Language Models",
  "paper_ids": [
    "paper-uuid-1",
    "paper-uuid-2",
    "paper-uuid-3"
  ],
  "options": {
    "extract_methodologies": true,
    "compare_findings": true,
    "identify_themes": true,
    "identify_contradictions": true,
    "identify_potential_research_gaps": true,
    "generate_citations": true
  }
}
```

**Response – 202 Accepted**

```json
{
  "success": true,
  "data": {
    "review_id": "uuid",
    "job_id": "uuid",
    "status": "QUEUED"
  },
  "error": null,
  "request_id": "uuid"
}
```

### 10.2 List Literature Reviews

```http
GET /workspaces/{workspace_id}/literature-reviews
```

### 10.3 Get Literature Review

```http
GET /literature-reviews/{review_id}
```

### 10.4 Get Review Generation Status

```http
GET /literature-reviews/{review_id}/status
```

### 10.5 Get Generated Review Content

```http
GET /literature-reviews/{review_id}/result
```

**Response**

```json
{
  "success": true,
  "data": {
    "review_id": "uuid",
    "status": "COMPLETED",
    "title": "Energy Efficiency in Large Language Models",
    "sections": [
      {
        "section_id": "uuid",
        "title": "Introduction",
        "content": "This review examines..."
      },
      {
        "section_id": "uuid",
        "title": "Methodology Comparison",
        "content": "The analyzed papers use..."
      },
      {
        "section_id": "uuid",
        "title": "Potential Research Gaps",
        "content": "Within the analyzed literature..."
      }
    ],
    "citations": [],
    "created_at": "2026-12-10T08:30:00Z"
  },
  "error": null,
  "request_id": "uuid"
}
```

### 10.6 Update Review

```http
PATCH /literature-reviews/{review_id}
```

**Request**

```json
{
  "title": "Updated Literature Review Title"
}
```

### 10.7 Delete Review

```http
DELETE /literature-reviews/{review_id}
```

Generated research content must remain editable by authorized workspace members.

---

## 11. Job and Processing APIs

The frontend needs to track long-running operations without repeatedly requesting unnecessary information.

### 11.1 List Workspace Jobs

```http
GET /workspaces/{workspace_id}/jobs?limit=20&cursor=
```

### 11.2 Get Job Details

```http
GET /jobs/{job_id}
```

**Response**

```json
{
  "success": true,
  "data": {
    "job_id": "uuid",
    "resource_type": "PAPER_INGESTION",
    "resource_id": "uuid",
    "status": "PROCESSING",
    "progress": 65,
    "current_stage": "GENERATING_EMBEDDINGS",
    "created_at": "2026-12-10T08:00:00Z",
    "completed_at": null,
    "error": null
  },
  "error": null,
  "request_id": "uuid"
}
```

### 11.3 Cancel Job

```http
POST /jobs/{job_id}/cancel
```

**Response**

```json
{
  "success": true,
  "data": {
    "job_id": "uuid",
    "status": "CANCEL_REQUESTED"
  },
  "error": null,
  "request_id": "uuid"
}
```

Cancellation is a request, not an immediate guarantee. The Core Backend coordinates cancellation with Python when the job is AI-owned.

### 11.4 Job Status Values

```text
PENDING_UPLOAD
UPLOADING
UPLOADED
QUEUED
PROCESSING
COMPLETED
FAILED
CANCEL_REQUESTED
CANCELLED
```

Not every job uses every status.

---

## 12. Real-Time Updates Using SSE

ResearchMate should support real-time updates for:

- PDF ingestion progress.
- AI chat responses.
- Literature review generation.
- Job completion and failure.

The frontend connects only to Java.

### 12.1 Workspace Event Stream

```http
GET /workspaces/{workspace_id}/events
```

**Response content type**

```http
Content-Type: text/event-stream
```

Example:

```text
event: connected
data: {"connection_id":"uuid"}

event: job_progress
data: {
  "job_id":"uuid",
  "resource_type":"PAPER_INGESTION",
  "status":"PROCESSING",
  "progress":65,
  "stage":"GENERATING_EMBEDDINGS"
}

event: message_completed
data: {
  "message_id":"uuid",
  "status":"COMPLETED"
}

event: review_completed
data: {
  "review_id":"uuid",
  "status":"COMPLETED"
}
```

### 12.2 Chat Streaming

```http
GET /conversations/{conversation_id}/messages/{message_id}/stream
```

Example:

```text
event: message_started
data: {"message_id":"uuid"}

event: token
data: {"text":"The"}

event: token
data: {"text":" research"}

event: token
data: {"text":" suggests..."}

event: citations
data: {"citations":[]}

event: message_completed
data: {"message_id":"uuid","status":"COMPLETED"}
```

### 12.3 SSE Rules

- Java owns the frontend-facing SSE connection.
- Java may proxy the internal Python stream or publish updates after receiving AI results.
- Verify workspace membership before establishing the stream.
- Use heartbeat events to keep connections alive.
- Support reconnection and event replay where practical.
- Use `Last-Event-ID` when the event store supports reliable replay.
- Do not send private workspace events to unauthorized members.
- SSE is one-way communication; use REST for commands and updates.

For the MVP, start with job progress SSE and add token streaming after basic chat works.

---

## 13. User Preferences APIs

### 13.1 Get Preferences

```http
GET /users/me/preferences
```

### 13.2 Update Preferences

```http
PATCH /users/me/preferences
```

**Request**

```json
{
  "theme": "DARK",
  "language": "EN",
  "default_chat_model": "configured-model",
  "notifications_enabled": true
}
```

The backend validates supported preferences and model availability. Model configuration must not allow the frontend to bypass subscription or usage restrictions.

---

## 14. Usage APIs

### 14.1 Get Usage Summary

```http
GET /users/me/usage
```

**Response**

```json
{
  "success": true,
  "data": {
    "period": "MONTHLY",
    "papers_uploaded": 12,
    "queries_used": 85,
    "reviews_generated": 3,
    "limits": {
      "papers": 50,
      "queries": 200,
      "reviews": 10
    }
  },
  "error": null,
  "request_id": "uuid"
}
```

Usage values and limits are illustrative. The backend is authoritative for usage accounting.

---

## 15. Standard Response Format

All normal JSON endpoints should use the following response structure.

### Success

```json
{
  "success": true,
  "data": {},
  "error": null,
  "request_id": "uuid"
}
```

### Error

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "The requested resource was not found.",
    "details": {},
    "retryable": false
  },
  "request_id": "uuid",
  "timestamp": "2026-12-10T08:00:00Z"
}
```

For SSE and direct object-storage uploads, the transport-specific response format takes precedence.

---

## 16. HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 202 | Request accepted for asynchronous processing |
| 204 | Successful operation with no response body |
| 400 | Invalid request |
| 401 | User not authenticated |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 409 | Resource conflict |
| 413 | File too large |
| 415 | Unsupported media type |
| 422 | Validation failed |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 502 | Upstream service failure |
| 503 | Service unavailable |
| 504 | Upstream timeout |

---

## 17. Error Codes

| Error Code | Description |
|---|---|
| `VALIDATION_FAILED` | Invalid request data |
| `AUTHENTICATION_REQUIRED` | User is not authenticated |
| `INVALID_CREDENTIALS` | Invalid login details |
| `EMAIL_ALREADY_EXISTS` | Email already registered |
| `WORKSPACE_NOT_FOUND` | Workspace not found |
| `WORKSPACE_ACCESS_DENIED` | User cannot access workspace |
| `INSUFFICIENT_WORKSPACE_ROLE` | User lacks required role |
| `PAPER_NOT_FOUND` | Paper not found |
| `PAPER_FILE_NOT_FOUND` | PDF file not found |
| `UPLOAD_EXPIRED` | Upload URL expired |
| `UPLOAD_VERIFICATION_FAILED` | Uploaded file verification failed |
| `UNSUPPORTED_FILE_TYPE` | Unsupported file |
| `PROCESSING_JOB_NOT_FOUND` | Job not found |
| `PROCESSING_FAILED` | Document processing failed |
| `CONVERSATION_NOT_FOUND` | Conversation not found |
| `MESSAGE_NOT_FOUND` | Message not found |
| `AI_SERVICE_UNAVAILABLE` | AI service unavailable |
| `AI_GENERATION_FAILED` | AI response generation failed |
| `INSUFFICIENT_EVIDENCE` | Insufficient research evidence |
| `USAGE_LIMIT_EXCEEDED` | User exceeded allowed usage |
| `RESOURCE_CONFLICT` | Conflicting operation |
| `INTERNAL_SERVER_ERROR` | Unexpected error |

---

## 18. Frontend API Integration Guidelines

### 18.1 API Client

Create a centralized API client rather than calling `fetch()` independently throughout the application.

Suggested structure:

```text
frontend/
└── src/
    ├── lib/
    │   ├── api/
    │   │   ├── client.ts
    │   │   ├── auth.api.ts
    │   │   ├── users.api.ts
    │   │   ├── workspaces.api.ts
    │   │   ├── papers.api.ts
    │   │   ├── conversations.api.ts
    │   │   ├── reviews.api.ts
    │   │   └── jobs.api.ts
    │   └── types/
    │       ├── api.types.ts
    │       ├── auth.types.ts
    │       ├── paper.types.ts
    │       ├── workspace.types.ts
    │       └── conversation.types.ts
    └── features/
        ├── auth/
        ├── workspaces/
        ├── papers/
        ├── chat/
        ├── literature-reviews/
        └── jobs/
```

### 18.2 Centralized API Configuration

Example:

```typescript
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL;

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const response = await fetch(
    `${API_BASE_URL}${endpoint}`,
    {
      ...options,
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    }
  );

  const result = await response.json();

  if (!response.ok) {
    throw new Error(
      result.error?.message ?? "Something went wrong"
    );
  }

  return result.data as T;
}
```

This is an illustrative starting point. Production implementation should also handle empty responses, non-JSON responses, CSRF tokens, typed API errors, and controlled session refresh without retry loops.

### 18.3 API State Management

Recommended:

- TanStack Query or RTK Query for server-state fetching and caching.
- React state for local UI state.
- SSE for real-time updates.
- Centralized API types.
- Consistent loading, success and error handling.

Avoid duplicating server data in multiple unrelated state stores.

### 18.4 Environment Variables

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8080/api/v1
```

Only public configuration belongs in `NEXT_PUBLIC_` variables.

Never put database passwords, service tokens, MinIO credentials, or LLM API keys in frontend environment variables.

---

## 19. Initial API Endpoint Summary

| Module | Method | Endpoint |
|---|---|---|
| Auth | POST | `/auth/register` |
| Auth | POST | `/auth/login` |
| Auth | GET | `/auth/me` |
| Auth | POST | `/auth/refresh` |
| Auth | POST | `/auth/logout` |
| Auth | GET | `/auth/oauth/google` |
| Users | GET | `/users/me` |
| Users | PATCH | `/users/me` |
| Workspace | POST | `/workspaces` |
| Workspace | GET | `/workspaces` |
| Workspace | GET | `/workspaces/{id}` |
| Workspace | PATCH | `/workspaces/{id}` |
| Workspace | DELETE | `/workspaces/{id}` |
| Members | GET | `/workspaces/{id}/members` |
| Members | POST | `/workspaces/{id}/invitations` |
| Members | PATCH | `/workspaces/{id}/members/{memberId}` |
| Members | DELETE | `/workspaces/{id}/members/{memberId}` |
| Papers | GET | `/workspaces/{id}/papers` |
| Papers | POST | `/workspaces/{id}/papers` |
| Papers | GET | `/papers/{id}` |
| Papers | POST | `/papers/{id}/files/{fileId}/complete-upload` |
| Papers | GET | `/papers/{id}/processing-status` |
| Papers | DELETE | `/workspaces/{id}/papers/{paperId}` |
| Conversations | POST | `/workspaces/{id}/conversations` |
| Conversations | GET | `/workspaces/{id}/conversations` |
| Conversations | GET | `/conversations/{id}` |
| Conversations | GET | `/conversations/{id}/messages` |
| Messages | POST | `/conversations/{id}/messages` |
| Messages | GET | `/messages/{id}/status` |
| Messages | POST | `/messages/{id}/regenerate` |
| Messages | POST | `/messages/{id}/feedback` |
| Reviews | POST | `/workspaces/{id}/literature-reviews` |
| Reviews | GET | `/workspaces/{id}/literature-reviews` |
| Reviews | GET | `/literature-reviews/{id}` |
| Reviews | GET | `/literature-reviews/{id}/status` |
| Reviews | GET | `/literature-reviews/{id}/result` |
| Jobs | GET | `/workspaces/{id}/jobs` |
| Jobs | GET | `/jobs/{id}` |
| Jobs | POST | `/jobs/{id}/cancel` |
| Events | GET | `/workspaces/{id}/events` |
| Events | GET | `/conversations/{id}/messages/{messageId}/stream` |
| Usage | GET | `/users/me/usage` |

---

## 20. Implementation Roadmap

Implement frontend integration in the following order.

| Phase | Features | Priority |
|---|---|---|
| 1 | Centralized API client and common types | High |
| 2 | Registration, login, Google OAuth and sessions | High |
| 3 | User profile and workspace APIs | High |
| 4 | Workspace members and permissions | High |
| 5 | Paper upload and library management | High |
| 6 | Processing status and job tracking | High |
| 7 | Conversation creation and message history | High |
| 8 | RAG chat and citation rendering | High |
| 9 | Literature review generation and display | Medium |
| 10 | SSE updates and streaming chat | Medium |
| 11 | Preferences and usage dashboard | Later |

### First End-to-End Frontend Milestone

The first frontend milestone should allow a user to:

1. Register or sign in.
2. Create a workspace.
3. Upload a research paper.
4. View its processing status.
5. Open a workspace conversation.
6. Ask a question about the uploaded paper.
7. Receive an AI-generated answer.
8. View citations with paper and page references.

Once this workflow is complete, expand the interface with multi-paper comparison and literature review generation.

---

## 21. Final Design Principles

1. Next.js communicates only with Java Spring Boot.
2. Java owns authentication, authorization and business logic.
3. Python is an internal AI service.
4. Every workspace resource must be permission-checked.
5. Paper metadata and files are shared resources, not duplicated per workspace.
6. Conversations are workspace-scoped.
7. Long-running operations return job identifiers.
8. SSE is used for real-time updates.
9. API responses and errors follow a consistent structure.
10. Frontend code uses centralized API clients and typed contracts.
11. Sensitive credentials never reach the browser.
12. Research answers must preserve evidence and citation traceability.

**Document Status:** Proposed frontend–core API contract for ResearchMate.

**Next Step:** Review endpoint ownership, request/response structures, authentication and upload flows before implementing Spring Boot controllers and frontend API clients.`