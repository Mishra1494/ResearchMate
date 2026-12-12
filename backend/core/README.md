# ResearchMate Core Backend

The **ResearchMate Core Backend** is the central application API and orchestration service for ResearchMate, built with **Java** and **Spring Boot**.

It owns user authentication, workspaces, shared paper metadata, conversations, literature review management, job tracking, and communication with the internal Python FastAPI AI service.

---

## Technology Stack

| Component | Version / Detail |
|---|---|
| Java Target | Java 21 LTS (`<java.version>21</java.version>`) |
| Spring Boot | `4.2.0` |
| Build Tool | Apache Maven (Maven Wrapper `mvnw` / `mvnw.cmd` included) |
| Web Stack | Spring Web MVC (`spring-boot-starter-webmvc`) |
| Validation | Bean Validation (`spring-boot-starter-validation`) |
| Observability | Spring Boot Actuator (`spring-boot-starter-actuator`) |
| Dev Experience | Spring Boot DevTools (`spring-boot-devtools`, optional runtime) |

---

## Project Structure

Organized by feature/module around `com.researchmate`:

```text
backend/core/
├── .mvn/
│   └── wrapper/
│       └── maven-wrapper.properties
├── src/
│   ├── main/
│   │   ├── java/com/researchmate/
│   │   │   ├── ResearchMateApplication.java
│   │   │   ├── common/
│   │   │   │   ├── config/
│   │   │   │   │   └── RequestIdFilter.java
│   │   │   │   ├── exception/
│   │   │   │   │   ├── ErrorCode.java
│   │   │   │   │   └── GlobalExceptionHandler.java
│   │   │   │   └── response/
│   │   │   │       ├── ApiErrorDetail.java
│   │   │   │       ├── ApiErrorResponse.java
│   │   │   │       └── ApiResponse.java
│   │   │   └── health/
│   │   │       ├── HealthController.java
│   │   │       └── HealthResponse.java
│   │   └── resources/
│   │       └── application.yml
│   └── test/
│       └── java/com/researchmate/
│           ├── ResearchMateApplicationTests.java
│           └── health/
│               └── HealthControllerTest.java
├── mvnw
├── mvnw.cmd
├── pom.xml
└── README.md
```

---

## Prerequisites

- **JDK 21 LTS** (or newer compatible JDK, e.g., JDK 22) available on `PATH` or configured via `JAVA_HOME`.
- **Maven Wrapper** (`.\mvnw.cmd` on Windows, `./mvnw` on Linux/macOS) — no global Maven installation required.

---

## Environment Variables

All environment-specific settings in `src/main/resources/application.yml` are driven by environment variables with safe local defaults:

| Variable | Default | Description |
|---|---|---|
| `SPRING_PROFILES_ACTIVE` | `dev` | Active Spring profile (`dev` or `prod`) |
| `SERVER_PORT` | `8080` | HTTP server port |
| `ACTUATOR_ENDPOINTS` | `health,info` | Comma-separated Actuator web endpoints |
| `ACTUATOR_HEALTH_SHOW_DETAILS` | `always` (`dev`) / `never` (`prod`) | Actuator `/actuator/health` detail visibility |
| `LOG_LEVEL_ROOT` | `INFO` (`dev`) / `WARN` (`prod`) | Root logger level |
| `LOG_LEVEL_APP` | `DEBUG` (`dev`) / `INFO` (`prod`) | `com.researchmate` logger level |

> **Note:** Database, Redis, MinIO, OAuth, and internal AI service variables will be added in subsequent setup tasks. Never commit secrets to Git.

---

## Running Locally

From `backend/core/`:

### Windows (PowerShell / CMD)

```powershell
.\mvnw.cmd spring-boot:run
```

Run on a custom port or profile:

```powershell
$env:SERVER_PORT = "8081"
$env:SPRING_PROFILES_ACTIVE = "dev"
.\mvnw.cmd spring-boot:run
```

### Linux / macOS

```bash
./mvnw spring-boot:run
```

### Build an Executable JAR

```powershell
.\mvnw.cmd clean package
java -jar target/researchmate-core-0.0.1-SNAPSHOT.jar
```

---

## Running Tests

From `backend/core/`:

```powershell
.\mvnw.cmd test
```

---

## Health Endpoints

Once running (default `http://localhost:8080`):

### Public Service Health

```http
GET /api/v1/health
```

Example response (`200 OK`):

```json
{
  "success": true,
  "service": "researchmate-core",
  "status": "UP"
}
```

### Spring Boot Actuator Health

```http
GET /actuator/health
```

Example response (`200 OK`, with `dev` profile):

```json
{
  "status": "UP",
  "groups": [
    "liveness",
    "readiness"
  ]
}
```
