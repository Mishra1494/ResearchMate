# Prompt 02 – Set Up Java and Spring Boot for ResearchMate

**Date:** 2026-12-10  
**Prompt Completion:** 100%  
**Project Milestone:** Core Backend foundation (`backend/core/`) initialized, configured, tested, and verified.

---

## 1. Prompt Requirements & Scope

- **Assigned Scope:** Java and Spring Boot Core Backend environment setup ONLY inside `backend/core/`.
- **Explicit Exclusions:** Do not implement Python/FastAPI, Next.js, database tables/Flyway migrations, authentication, PDF upload, RAG, or business modules; do not introduce Eureka, Kafka, or Kubernetes; do not modify unrelated project files or system environment variables.
- **Required Deliverables:**
  1. Inspect installed Java, `javac`, `JAVA_HOME`, and Maven environment on Windows.
  2. Initialize Maven + Maven Wrapper Spring Boot project (`com.researchmate`) with feature/module packaging, Actuator, Web, Validation, and DevTools.
  3. Configure `application.yml` (`researchmate-core`, configurable port default `8080`, `dev`/`prod` profiles, env-based config, logging, Actuator health enabled, no DB config or hardcoded secrets).
  4. Implement `GET /api/v1/health` returning `{"success": true, "service": "researchmate-core", "status": "UP"}`.
  5. Add JUnit 5 + Spring Boot tests (context load, HTTP 200 health endpoint, Actuator health).
  6. Create `backend/core/README.md`.
  7. Compile, test, start the app, verify `/api/v1/health` and `/actuator/health`, and report results.

---

## 2. Completion Breakdown

| Task Item | Status | Completion |
|---|---|---:|
| Environment & repository inspection | Completed | 100% |
| Spring Boot project & Maven Wrapper initialization (`backend/core/`) | Completed | 100% |
| `application.yml` configuration (`dev`/`prod` profiles, env vars, logging, Actuator) | Completed | 100% |
| Common infrastructure (`RequestIdFilter`, `ApiResponse`, `ApiErrorResponse`, `ErrorCode`, `GlobalExceptionHandler`) | Completed | 100% |
| `GET /api/v1/health` endpoint (`HealthController`, `HealthResponse`) | Completed | 100% |
| JUnit 5 + MockMvc tests (`ResearchMateApplicationTests`, `HealthControllerTest`) | Completed | 100% |
| `backend/core/README.md` documentation | Completed | 100% |
| Validation (`clean test`, `spring-boot:run`, live HTTP verification) | Completed | 100% |

---

## 3. Environment & Version Decisions

- **Installed JDK:** Java `22` / `javac 22` at `C:\Program Files\Java\jdk-22` (no JDK 21 installation present on the system; `JAVA_HOME` unset, resolved via `PATH`).
- **Installed Maven:** Apache Maven `3.9.10` globally (`C:\Program Files\Apache\Maven\apache-maven-3.9.10`); Maven Wrapper `3.10.2` configured inside `backend/core/`.
- **Target Java Version:** `<java.version>21</java.version>` (Java 21 LTS bytecode compiled via `javac 22 --release 21`).
- **Spring Boot Version:** `4.2.0` (`spring-boot-starter-parent:4.2.0`, verified as the latest stable release on Maven Central).
- **Note on Spring Boot 4.2.0 Artifacts:**
  - `start.spring.io` metadata returned `4.2.0.RELEASE` while Maven Central publishes `4.2.0` — `pom.xml` uses `4.2.0`.
  - Spring Boot 4 uses `spring-boot-starter-webmvc` / `spring-boot-starter-webmvc-test`, Jackson 3 (`tools.jackson.core:jackson-databind:3.1.8`) with `com.fasterxml.jackson.annotation` (`2.21`), and `@AutoConfigureMockMvc` under `org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc`.

---

## 4. Implementation Details & Files Created

### Build & Documentation
- `backend/core/pom.xml` — Maven configuration with `spring-boot-starter-parent:4.2.0`, `<java.version>21</java.version>`, and dependencies:
  - `spring-boot-starter-webmvc` (REST controllers, embedded Tomcat `11.0.27`, Jackson)
  - `spring-boot-starter-actuator` (`/actuator/health`, `/actuator/info`)
  - `spring-boot-starter-validation` (Bean Validation / Hibernate Validator)
  - `spring-boot-devtools` (`runtime`, `optional`)
  - `spring-boot-starter-webmvc-test`, `spring-boot-starter-actuator-test`, `spring-boot-starter-validation-test` (`test`)
- `backend/core/.mvn/wrapper/maven-wrapper.properties`, `backend/core/mvnw`, `backend/core/mvnw.cmd` — Maven Wrapper `3.10.2` (`only-script`).
- `backend/core/.gitignore`, `backend/core/.gitattributes` — Ignores `target/`, wrapper JAR, and IDE files.
- `backend/core/README.md` — Documents Java/Spring Boot versions, project structure, environment variables, local run commands, test commands, and health endpoints.

### Application Configuration
- `backend/core/src/main/resources/application.yml`
  - `spring.application.name: researchmate-core`
  - `spring.profiles.active: ${SPRING_PROFILES_ACTIVE:dev}`
  - `server.port: ${SERVER_PORT:8080}`, `server.shutdown: graceful`, stacktrace/message exposure disabled
  - `management.endpoints.web.exposure.include: ${ACTUATOR_ENDPOINTS:health,info}`
  - Correlation-ID logging pattern (`[req:%X{requestId:-}]`)
  - `dev` profile (`show-details: always`, `com.researchmate: DEBUG`) and `prod` profile (`show-details: never`, `root: WARN`, `com.researchmate: INFO`)

### Java Source (`backend/core/src/main/java/com/researchmate/`)
- `ResearchMateApplication.java` — `@SpringBootApplication` entry point.
- `common/config/RequestIdFilter.java` — `OncePerRequestFilter` (`Ordered.HIGHEST_PRECEDENCE`) that propagates or generates `X-Request-ID` (max length 128), sets request attribute `requestId`, populates SLF4J MDC `requestId`, and echoes `X-Request-ID` on responses.
- `common/response/ApiResponse.java` — Generic success record (`success`, `data`, `error`, `request_id`).
- `common/response/ApiErrorDetail.java` — Error detail record (`code`, `message`, `details`, `retryable`).
- `common/response/ApiErrorResponse.java` — Standard error envelope (`success`, `data`, `error`, `request_id`, `timestamp`) aligned with `docs/api-contracts/03-api-error-handling.md`.
- `common/exception/ErrorCode.java` — Enum mapping `VALIDATION_FAILED` (400), `INVALID_REQUEST` (400), `RESOURCE_NOT_FOUND` (404), and `INTERNAL_SERVER_ERROR` (500).
- `common/exception/GlobalExceptionHandler.java` — `@RestControllerAdvice` handling `MethodArgumentNotValidException` (field-level `fields` list), `HttpMessageNotReadableException`, `NoResourceFoundException`, and generic `Exception` (logged with `requestId`, no stack traces exposed).
- `health/HealthResponse.java` — Record (`success`, `service`, `status`).
- `health/HealthController.java` — `@RestController` mapped to `/api/v1/health`, injecting `${spring.application.name:researchmate-core}` and returning `{"success":true,"service":"researchmate-core","status":"UP"}`.

### Tests (`backend/core/src/test/java/com/researchmate/`)
- `ResearchMateApplicationTests.java` — `@SpringBootTest` context load test.
- `HealthControllerTest.java` — `@SpringBootTest` + `@AutoConfigureMockMvc` tests for:
  1. `GET /api/v1/health` → `200 OK`, `X-Request-ID` header present, `success=true`, `service="researchmate-core"`, `status="UP"`.
  2. `GET /actuator/health` → `200 OK`, `status="UP"`.
  3. `GET /api/v1/non-existent-endpoint` with `X-Request-ID: test-req-123` → `404 Not Found`, echoed `X-Request-ID`, `success=false`, `error.code="RESOURCE_NOT_FOUND"`, `request_id="test-req-123"`, `timestamp` present.

---

## 5. Verification Results

- **Build & Unit/Integration Tests (`.\mvnw.cmd clean test`):**
  - Compiled 9 main files and 2 test files (`javac` release 21).
  - `Tests run: 4, Failures: 0, Errors: 0, Skipped: 0` (`BUILD SUCCESS`).
- **Live Server Verification (`.\mvnw.cmd spring-boot:run`):**
  - Tomcat started on port `8080` in `4.25s` (`dev` profile).
  - `GET http://localhost:8080/api/v1/health` → `200 OK`, `X-Request-ID: 53e578ef-902a-440f-aaea-c2b1da6ce7eb`, body `{"success":true,"service":"researchmate-core","status":"UP"}`.
  - `GET http://localhost:8080/actuator/health` → `200 OK`, `status: "UP"` with `liveness` and `readiness` groups (`livenessState`, `readinessState`, `diskSpace`, `ping`, `ssl`).
  - Stopped server cleanly after verification (port `8080` verified free).
- **Isolation Check:** `git status --short` confirmed no unrelated directories (`backend/ai/`, `frontend/`, `infrastructure/`, `scripts/`, root `README.md`, `.gitignore`, `.env`, `.env.example`) were altered.

---

## 6. Remaining / Next Recommended Steps

- Optional local setup: Install Eclipse Temurin JDK 21 LTS and set `JAVA_HOME` if strict JDK 21 runtime parity is desired.
- Next engineering milestones (out of scope for Prompt 02):
  1. Docker Compose infrastructure (`PostgreSQL + pgvector`, `Redis`, `MinIO`, `.env.example`).
  2. Python FastAPI AI service initialization (`backend/ai/`).
  3. Next.js frontend initialization (`frontend/`).
  4. `core_schema` Flyway migrations + Spring Data JPA + Spring Security (HTTP-only cookie/OAuth2 auth).
