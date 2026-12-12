# API Error Handling and Failure Management

**File:** `docs/api-contracts/03-api-error-handling.md`  
**Project:** ResearchMate – AI Research Paper Assistant  
**Status:** Proposed Design  
**Version:** 1.0

---

## 1. Purpose

This document defines a centralized error-handling strategy for ResearchMate.

ResearchMate consists of multiple services:

- Next.js frontend.
- Java Spring Boot Core Backend.
- Python FastAPI AI Backend.
- PostgreSQL.
- Redis.
- MinIO Object Storage.
- Background AI workers.
- External LLM and embedding providers.

Failures can occur at any layer. The system must handle these failures consistently without exposing sensitive information or losing important processing state.

This document covers:

1. Standard API error responses.
2. Error classification and codes.
3. Frontend error handling.
4. Java Spring Boot exception handling.
5. Python FastAPI exception handling.
6. Service-to-service error propagation.
7. Retry and timeout strategies.
8. Asynchronous job failures.
9. Logging and monitoring.
10. Request tracing and correlation.
11. Recovery and fallback strategies.

## 2. Error Handling Architecture

Each service is responsible for handling errors within its own boundary.

```mermaid
flowchart TD
    A[Next.js Frontend]
    B[Java Spring Boot]
    C[Python FastAPI]
    D[AI Workers]
    E[(PostgreSQL)]
    F[(Redis)]
    G[MinIO]
    H[External LLM Provider]

    A -->|API Request| B
    B -->|Internal API| C

    B --> E
    B --> G

    C --> E
    C --> F
    C --> H

    F --> D
    D --> G
    D --> H

    B --> I[Centralized Error Handling]
    C --> I
    D --> I
```

### Responsibility Matrix

| Component | Error-handling responsibility |
|---|---|
| Next.js | Display errors and handle user recovery |
| Java Core | Validate requests, permissions and application operations |
| Python AI | Handle AI pipeline and processing failures |
| AI Workers | Handle background job failures and retries |
| Database | Report persistence and constraint failures |
| Redis | Report cache and queue failures |
| MinIO | Report upload and storage failures |
| External providers | Report model and API failures |

**Core principle:** Every service handles its own exceptions and returns a standardized error response to its caller.

The frontend should never receive raw Python stack traces, Java exception messages, database errors or provider credentials.

---

## 3. Standard API Error Response

All JSON APIs should use a consistent error structure.

### 3.1 Error Response Format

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
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2026-12-10T08:00:00Z"
}
```

### Field Description

| Field | Description |
|---|---|
| `success` | Always false |
| `data` | Null for failed requests |
| `error.code` | Stable application error code |
| `error.message` | Safe, user-readable message |
| `error.details` | Optional structured error details |
| `error.retryable` | Whether retry may be appropriate |
| `request_id` | Request correlation identifier |
| `timestamp` | UTC error timestamp |

### 3.2 Validation Error Response

Validation errors may contain multiple field-level details.

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "Please correct the invalid fields.",
    "details": {
      "fields": [
        {
          "field": "email",
          "code": "INVALID_EMAIL",
          "message": "Enter a valid email address."
        },
        {
          "field": "password",
          "code": "PASSWORD_TOO_SHORT",
          "message": "Password does not meet the minimum length."
        }
      ]
    },
    "retryable": false
  },
  "request_id": "uuid",
  "timestamp": "2026-12-10T08:00:00Z"
}
```

### 3.3 Rules

- Error codes must remain stable across services.
- Messages must be understandable to users.
- Internal stack traces must never be returned.
- Sensitive request data must not appear in error details.
- Validation errors should identify the relevant field.
- The same error code should have consistent meaning throughout the application.

---

## 4. HTTP Status Code Standards

Use HTTP status codes according to the type of failure.

| HTTP Status | Meaning | Example |
|---|---|---|
| 400 | Bad Request | Malformed request |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | User lacks workspace permission |
| 404 | Not Found | Paper or conversation not found |
| 409 | Conflict | Duplicate or conflicting operation |
| 413 | Payload Too Large | PDF exceeds upload limit |
| 415 | Unsupported Media Type | Invalid file type |
| 422 | Unprocessable Entity | Valid JSON but invalid business input |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Unexpected application exception |
| 502 | Bad Gateway | Invalid or failed upstream response |
| 503 | Service Unavailable | AI service temporarily unavailable |
| 504 | Gateway Timeout | Upstream service timeout |

### Important distinction

A long-running AI job that has failed is not necessarily an HTTP 500 response.

For example:

- The API successfully accepted an ingestion job.
- The worker started processing.
- PDF parsing later failed.

The job status should become `FAILED`, while the original job-creation API remains a successful `202 Accepted` response.

---

## 5. Error Classification

Errors should be classified according to their source and recovery behavior.

### 5.1 Client Errors

Caused by invalid or unauthorized requests.

Examples:

- Invalid email.
- Missing required fields.
- Unsupported PDF format.
- Invalid workspace ID.
- Unauthorized workspace access.
- Usage limit exceeded.

These errors should not be retried automatically.

### 5.2 Application Errors

Caused by business logic or application state.

Examples:

- Paper already exists.
- Conversation is archived.
- Invitation expired.
- Processing job does not exist.
- User lacks the required workspace role.

The frontend should display an appropriate message and offer an action when possible.

### 5.3 Infrastructure Errors

Caused by unavailable infrastructure or dependencies.

Examples:

- PostgreSQL unavailable.
- Redis unavailable.
- MinIO unavailable.
- Network connection failure.
- Internal service timeout.

Some infrastructure errors are temporary and may be retried.

### 5.4 AI Processing Errors

Caused by AI-specific operations.

Examples:

- PDF parsing failure.
- Embedding generation failure.
- Vector search failure.
- LLM provider timeout.
- Invalid model response.
- Insufficient retrieved evidence.

These errors should be tracked separately from general application errors.

### 5.5 External Provider Errors

Caused by third-party services.

Examples:

- LLM provider rate limit.
- Embedding provider unavailable.
- Invalid provider credentials.
- Provider quota exhausted.

The AI service should translate provider-specific errors into ResearchMate application error codes.

---

## 6. Central Error Code Registry

Use a centralized error-code registry so frontend, Java and Python interpret errors consistently.

### 6.1 Authentication Errors

| Error Code | HTTP | Description | Retryable |
|---|---:|---|---|
| `AUTHENTICATION_REQUIRED` | 401 | User not authenticated | No |
| `INVALID_CREDENTIALS` | 401 | Invalid login credentials | No |
| `TOKEN_EXPIRED` | 401 | Session credential expired | After refresh |
| `INVALID_TOKEN` | 401 | Invalid authentication token | No |
| `ACCOUNT_DISABLED` | 403 | Account is disabled | No |
| `EMAIL_ALREADY_EXISTS` | 409 | Email already registered | No |
| `OAUTH_AUTHENTICATION_FAILED` | 401 | OAuth authentication failed | Depends |

### 6.2 Authorization Errors

| Error Code | HTTP | Description | Retryable |
|---|---:|---|---|
| `ACCESS_DENIED` | 403 | Resource access denied | No |
| `WORKSPACE_ACCESS_DENIED` | 403 | User cannot access workspace | No |
| `INSUFFICIENT_WORKSPACE_ROLE` | 403 | Insufficient workspace permissions | No |
| `PAPER_ACCESS_DENIED` | 403 | User cannot access paper | No |
| `CONVERSATION_ACCESS_DENIED` | 403 | User cannot access conversation | No |

### 6.3 Validation Errors

| Error Code | HTTP | Description | Retryable |
|---|---:|---|---|
| `VALIDATION_FAILED` | 400 | Invalid request fields | No |
| `INVALID_REQUEST` | 400 | Malformed request | No |
| `INVALID_EMAIL` | 400 | Invalid email address | No |
| `INVALID_UUID` | 400 | Invalid identifier | No |
| `UNSUPPORTED_FILE_TYPE` | 415 | Unsupported file type | No |
| `FILE_TOO_LARGE` | 413 | File exceeds size limit | No |
| `INVALID_PAPER_SCOPE` | 422 | Invalid retrieval scope | No |

### 6.4 Resource Errors

| Error Code | HTTP | Description | Retryable |
|---|---:|---|---|
| `USER_NOT_FOUND` | 404 | User not found | No |
| `WORKSPACE_NOT_FOUND` | 404 | Workspace not found | No |
| `PAPER_NOT_FOUND` | 404 | Paper not found | No |
| `PAPER_FILE_NOT_FOUND` | 404 | PDF version not found | No |
| `CONVERSATION_NOT_FOUND` | 404 | Conversation not found | No |
| `MESSAGE_NOT_FOUND` | 404 | Message not found | No |
| `REVIEW_NOT_FOUND` | 404 | Literature review not found | No |
| `JOB_NOT_FOUND` | 404 | Processing job not found | No |

### 6.5 Upload and Ingestion Errors

| Error Code | HTTP / Job | Description | Retryable |
|---|---|---|---|
| `UPLOAD_EXPIRED` | 409 | Upload URL expired | No; request new URL |
| `UPLOAD_VERIFICATION_FAILED` | 422 | Uploaded object verification failed | Depends |
| `CHECKSUM_MISMATCH` | 422 | Uploaded file checksum mismatch | No |
| `PDF_PARSE_FAILED` | Job failure | PDF parsing failed | Usually no |
| `PDF_PASSWORD_PROTECTED` | Job failure | PDF requires a password | No |
| `TEXT_EXTRACTION_FAILED` | Job failure | Text extraction failed | Depends |
| `EMBEDDING_GENERATION_FAILED` | Job failure | Embedding generation failed | Yes |
| `VECTOR_STORE_UNAVAILABLE` | 503 / Job failure | Vector storage unavailable | Yes |
| `INGESTION_FAILED` | Job failure | General ingestion failure | Depends |

### 6.6 RAG and LLM Errors

| Error Code | HTTP | Description | Retryable |
|---|---:|---|---|
| `RETRIEVAL_FAILED` | 503 | Retrieval operation failed | Yes |
| `INSUFFICIENT_EVIDENCE` | 200 | No adequate supporting evidence | No |
| `LLM_PROVIDER_UNAVAILABLE` | 503 | Model provider unavailable | Yes |
| `LLM_RATE_LIMITED` | 429 | Provider rate limit exceeded | Yes |
| `LLM_QUOTA_EXCEEDED` | 503 | Provider quota exhausted | No, until quota restored |
| `LLM_GENERATION_FAILED` | 502 | Model generation failed | Depends |
| `INVALID_MODEL_RESPONSE` | 502 | Model returned unusable output | Depends |
| `CONTEXT_LENGTH_EXCEEDED` | 422 | Input exceeds model context limit | No |

`INSUFFICIENT_EVIDENCE` is a successful query outcome when the system correctly determines that it cannot support an answer. It should not be treated as an infrastructure failure.

### 6.7 Infrastructure Errors

| Error Code | HTTP | Description | Retryable |
|---|---:|---|---|
| `DATABASE_UNAVAILABLE` | 503 | Database unavailable | Yes |
| `REDIS_UNAVAILABLE` | 503 | Redis unavailable | Depends |
| `OBJECT_STORAGE_UNAVAILABLE` | 503 | MinIO unavailable | Yes |
| `AI_SERVICE_UNAVAILABLE` | 503 | AI service unavailable | Yes |
| `AI_SERVICE_TIMEOUT` | 504 | AI service timed out | Depends |
| `INTERNAL_SERVER_ERROR` | 500 | Unexpected internal failure | Depends |

---

## 7. Frontend Error Handling

The Next.js frontend should handle errors consistently through a centralized API client.

### 7.1 Error Handling Flow

```mermaid
flowchart TD
    A[Frontend API Request]
    B[Receive Response]
    C{HTTP Success?}
    D[Return Data]
    E[Parse Error Response]
    F{Error Type}
    G[Show Validation Errors]
    H[Redirect to Login]
    I[Show Permission Message]
    J[Show Resource Not Found]
    K[Show Retry Option]
    L[Show Generic Error]

    A --> B
    B --> C
    C -->|Yes| D
    C -->|No| E
    E --> F

    F -->|400 or 422| G
    F -->|401| H
    F -->|403| I
    F -->|404| J
    F -->|Temporary Failure| K
    F -->|Other| L
```

### 7.2 Recommended Frontend Behavior

| Error | Frontend behavior |
|---|---|
| 400 | Display validation errors |
| 401 | Attempt controlled session refresh or redirect to login |
| 403 | Display access denied message |
| 404 | Display resource not found |
| 409 | Explain the conflict and possible next action |
| 413 | Ask user to upload a smaller file |
| 422 | Display validation or processing input error |
| 429 | Display rate limit information |
| 500 | Display generic error and request ID |
| 502 / 503 / 504 | Display temporary service issue and retry option |

### 7.3 Centralized Error Handler

Suggested TypeScript structure:

```typescript
export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
  retryable?: boolean;
}

export interface ApiErrorResponse {
  success: false;
  data: null;
  error: ApiError;
  request_id: string;
  timestamp: string;
}

export class ApiException extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details?: Record<string, unknown>,
    public requestId?: string
  ) {
    super(message);
    this.name = "ApiException";
  }
}
```

The centralized API client should convert failed HTTP responses into `ApiException`.

### 7.4 User-Friendly Messages

Avoid showing raw backend errors.

Examples:

| Internal Error | User-Friendly Message |
|---|---|
| `AI_SERVICE_UNAVAILABLE` | AI services are temporarily unavailable. Please try again. |
| `PDF_PARSE_FAILED` | We couldn't extract content from this PDF. Please check the file. |
| `LLM_RATE_LIMITED` | The AI service is busy. Please try again shortly. |
| `INSUFFICIENT_EVIDENCE` | We couldn't find enough supporting evidence in your selected papers. |
| `WORKSPACE_ACCESS_DENIED` | You don't have permission to access this workspace. |

Do not display internal service names, database details or stack traces.

---

## 8. Java Spring Boot Error Handling

Java is the central application backend. It must convert application and downstream errors into standardized API responses.

### 8.1 Exception Handling Architecture

Use Spring Boot's centralized exception handling through `@RestControllerAdvice`.

Suggested structure:

```text
backend/core/src/main/java/com/researchmate/
└── common/
    └── exception/
        ├── GlobalExceptionHandler.java
        ├── ApiErrorResponse.java
        ├── ErrorDetail.java
        ├── ErrorCode.java
        ├── BusinessException.java
        ├── ResourceNotFoundException.java
        ├── AccessDeniedException.java
        ├── ValidationException.java
        └── AiServiceException.java
```

### 8.2 Global Exception Handler

Illustrative implementation:

```java
@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(ResourceNotFoundException.class)
    public ResponseEntity<ApiErrorResponse> handleNotFound(
            ResourceNotFoundException ex) {

        return ResponseEntity
                .status(HttpStatus.NOT_FOUND)
                .body(ApiErrorResponse.of(
                        "RESOURCE_NOT_FOUND",
                        ex.getMessage()
                ));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiErrorResponse> handleValidation(
            MethodArgumentNotValidException ex) {

        return ResponseEntity
                .badRequest()
                .body(ApiErrorResponse.of(
                        "VALIDATION_FAILED",
                        "Please correct the invalid fields."
                ));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiErrorResponse> handleUnexpected(
            Exception ex) {

        return ResponseEntity
                .status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(ApiErrorResponse.of(
                        "INTERNAL_SERVER_ERROR",
                        "An unexpected error occurred."
                ));
    }
}
```

This is a starting example. The production implementation must also include:

- Field-level validation details.
- Correct handling of Spring Security exceptions.
- A consistent request ID.
- Structured logging.
- Appropriate error status mapping.
- Safe handling of all expected exception types.

### 8.3 Custom Exceptions

Use meaningful exceptions rather than throwing generic `RuntimeException` everywhere.

Examples:

```java
throw new ResourceNotFoundException(
    "PAPER_NOT_FOUND",
    "The requested paper was not found."
);
```

```java
throw new BusinessException(
    "USAGE_LIMIT_EXCEEDED",
    "Your monthly query limit has been reached."
);
```

### 8.4 Spring Security Errors

Authentication and authorization failures must also follow the standard response format.

Configure:

- `AuthenticationEntryPoint` for 401 responses.
- `AccessDeniedHandler` for 403 responses.

Do not rely on `@RestControllerAdvice` alone for every Spring Security failure.

---

## 9. Python FastAPI Error Handling

Python owns the AI processing layer. It must standardize errors from APIs, retrieval pipelines and workers.

### 9.1 Suggested Structure

```text
backend/ai/app/
└── core/
    ├── exceptions.py
    ├── error_codes.py
    ├── error_handlers.py
    ├── logging.py
    └── config.py
```

### 9.2 Custom Exceptions

Illustrative implementation:

```python
class AIServiceException(Exception):

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 500,
        retryable: bool = False
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retryable = retryable

        super().__init__(message)
```

### 9.3 FastAPI Exception Handler

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from datetime import datetime, timezone

app = FastAPI()

@app.exception_handler(AIServiceException)
async def ai_exception_handler(
    request: Request,
    exc: AIServiceException
):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "data": None,
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": {},
                "retryable": exc.retryable
            },
            "request_id": getattr(
                request.state, "request_id", None
            ),
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat()
        }
    )
```

This is an illustrative implementation. Production code should also register handlers for request validation, HTTP exceptions and unexpected exceptions.

### 9.4 Worker Error Handling

FastAPI request handlers and background workers have different error lifecycles.

For background processing:

1. Worker receives a queued job.
2. Worker starts processing.
3. Worker records its current stage.
4. An exception occurs.
5. Worker classifies the failure.
6. Worker retries if appropriate.
7. Worker marks the job `FAILED` after retries are exhausted.
8. Worker sends a lifecycle event to Java.

The worker must never silently discard failed jobs.

---

## 10. Java–Python Service Error Propagation

The Core Backend communicates with the AI service through internal REST APIs.

Java must translate Python errors into appropriate frontend-facing responses.

### 10.1 Error Propagation Flow

```mermaid
sequenceDiagram
    participant F as Frontend
    participant J as Java Core
    participant P as Python AI
    participant L as LLM Provider

    F->>J: Submit research query
    J->>J: Validate permissions
    J->>P: Internal AI request
    P->>L: Generate response
    L-->>P: Provider timeout
    P-->>J: LLM_PROVIDER_UNAVAILABLE
    J->>J: Map downstream error
    J-->>F: Standard API error
```

### 10.2 Error Mapping

| Python Error | Java Error | Frontend HTTP |
|---|---|---:|
| `INVALID_REQUEST` | `AI_REQUEST_INVALID` | 400 |
| `INSUFFICIENT_EVIDENCE` | `INSUFFICIENT_EVIDENCE` | 200 |
| `LLM_PROVIDER_UNAVAILABLE` | `AI_SERVICE_UNAVAILABLE` | 503 |
| `LLM_RATE_LIMITED` | `AI_RATE_LIMITED` | 503 or 429 |
| `VECTOR_STORE_UNAVAILABLE` | `AI_SERVICE_UNAVAILABLE` | 503 |
| `PROCESSING_TIMEOUT` | `AI_SERVICE_TIMEOUT` | 504 |
| `INTERNAL_AI_ERROR` | `AI_SERVICE_ERROR` | 502 |

The final HTTP status depends on the frontend operation and whether it has already been accepted as an asynchronous job.

### 10.3 Important Rules

- Do not expose Python stack traces to Java API consumers.
- Preserve the original downstream error code in internal logs.
- Return a safe application-level message.
- Preserve the same request ID across service calls.
- Do not convert every Python error into HTTP 500.
- Do not retry permanent validation or authorization failures.

For asynchronous operations, downstream processing errors should update job state rather than retroactively change the original job-creation response.

---

## 11. Retry and Timeout Strategy

Not all failures should be retried.

Retrying every failure can create duplicate jobs, duplicate LLM calls, unnecessary costs and additional load.

### 11.1 Retry Classification

| Failure | Retry? | Reason |
|---|---|---|
| Invalid request | No | Request must be corrected |
| Authentication failure | No | Credentials must be fixed |
| Authorization failure | No | Permission must be corrected |
| Database connection interruption | Yes | May be temporary |
| Redis unavailable | Depends | Depends on operation |
| MinIO temporary failure | Yes | May be temporary |
| LLM timeout | Depends | Outcome may be uncertain |
| LLM rate limit | Yes | Respect provider retry instructions |
| Invalid PDF | No | File must be corrected |
| Embedding provider timeout | Yes | May be temporary |
| Insufficient evidence | No | Not an infrastructure failure |

### 11.2 Exponential Backoff

Use exponential backoff with jitter for temporary failures.

Example:

```text
Attempt 1: Immediate
Attempt 2: Approximately 1 second
Attempt 3: Approximately 2 seconds
Attempt 4: Approximately 4 seconds
```

Actual delay should include jitter and respect upstream `Retry-After` instructions where available.

Set maximum attempts and maximum elapsed retry time.

### 11.3 Retry Strategy by Layer

| Layer | Recommended mechanism |
|---|---|
| Frontend | Limited retry for safe requests |
| Java → Python | Resilience4j |
| Python → LLM | Provider-aware retry logic |
| AI workers | Celery retry policy |
| Database | Connection pool and transaction retry where safe |
| Object storage | Bounded SDK retry |

### 11.4 Idempotency

Every retryable operation must be evaluated for idempotency.

Examples:

- Ingestion job creation: idempotency key.
- Literature review job creation: idempotency key.
- Chat message submission: unique message/request identifier.
- Job callbacks: unique event ID.
- PDF upload: checksum and file-version verification.

Do not assume an operation failed just because its response was lost. It may have completed successfully.

### 11.5 Circuit Breaker

Use Resilience4j on Java-to-Python communication.

The circuit breaker should:

- Open after repeated failures.
- Reject calls temporarily while open.
- Move into half-open state after a configured delay.
- Close when test calls succeed.

Do not use a circuit breaker to hide persistent authorization or validation failures.

---

## 12. Asynchronous Job Failure Management

PDF ingestion and literature review generation run asynchronously.

Their failures must be recorded independently of the HTTP request that created the job.

### 12.1 Job Lifecycle

```mermaid
stateDiagram-v2
    [*] --> QUEUED
    QUEUED --> PROCESSING
    PROCESSING --> COMPLETED
    PROCESSING --> RETRYING
    RETRYING --> PROCESSING
    RETRYING --> FAILED
    QUEUED --> CANCELLED
    PROCESSING --> CANCEL_REQUESTED
    CANCEL_REQUESTED --> CANCELLED
    CANCEL_REQUESTED --> COMPLETED
```

A job may complete despite a cancellation request if the operation has already passed a point where cancellation is possible.

### 12.2 Job Failure Structure

Example:

```json
{
  "job_id": "uuid",
  "status": "FAILED",
  "current_stage": "GENERATING_EMBEDDINGS",
  "attempt": 3,
  "max_attempts": 3,
  "error": {
    "code": "EMBEDDING_GENERATION_FAILED",
    "message": "Embedding generation could not be completed.",
    "retryable": true,
    "occurred_at": "2026-12-10T08:15:00Z"
  }
}
```

### 12.3 Retry Policy

Each job should record:

- Current attempt.
- Maximum attempts.
- Last error code.
- Last error timestamp.
- Current stage.
- Next retry time, if scheduled.
- Final status.

---

**Document Status:** Proposed API Error Handling Strategy for ResearchMate.

**Next Step:** Implement the `ApiErrorResponse` DTO, `GlobalExceptionHandler`, FastAPI exception handlers, and centralized frontend `ApiException` parser aligned with the error code registry above.