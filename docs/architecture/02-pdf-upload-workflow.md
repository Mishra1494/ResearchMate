# ResearchMate – PDF Upload and Document Ingestion Workflow

**Project:** ResearchMate – AI Research Paper Assistant  
**Document:** PDF Upload and Document Ingestion Workflow  
**Version:** 1.0  
**Status:** Initial Workflow Design

---

## 1. Overview

The PDF Upload and Document Ingestion Workflow describes how research papers are uploaded, validated, processed, and indexed within ResearchMate.

When a researcher uploads a PDF, the system stores the original document and initiates an asynchronous document processing pipeline.

The Python AI service extracts the document's content, divides it into meaningful chunks, generates vector embeddings, and stores the processed information in PostgreSQL using pgvector.

After successful processing, the document becomes available for semantic search, hybrid retrieval, and AI-powered question answering.

### Primary Objectives

- Securely upload research papers.
- Validate document format and accessibility.
- Preserve document structure and page-level information.
- Extract meaningful text from PDFs.
- Generate semantically meaningful chunks.
- Generate vector embeddings.
- Store chunks and embeddings for retrieval.
- Track document processing status.
- Support retries and failure recovery.

## 2. Components Involved

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js | PDF selection and upload |
| Core Backend | Java Spring Boot | Authentication, authorization and metadata |
| AI Backend | Python FastAPI | Document ingestion coordination |
| Ingestion Worker | Python | Background document processing |
| Object Storage | MinIO / S3 | Original PDF storage |
| Database | PostgreSQL | Document metadata and chunks |
| Vector Extension | pgvector | Vector storage and similarity search |
| Cache | Redis | Job coordination and temporary state |
| Embedding Provider | Sentence Transformers / API | Embedding generation |

## 3. High-Level Workflow

The complete document ingestion process follows this sequence:

```mermaid
flowchart TD
    A[Researcher selects PDF]
    B[Next.js Frontend]
    C[Java Backend]
    D[Authentication and Workspace Validation]
    E[Create Paper Record]
    F[Generate Presigned Upload URL]
    G[Upload PDF to Object Storage]
    H[Confirm Upload]
    I[Trigger Python Ingestion API]
    J[Schedule Background Job]
    K[Retrieve PDF]
    L[PDF Parsing and Text Extraction]
    M[Document Chunking]
    N[Embedding Generation]
    O[Store Chunks and Embeddings]
    P[Update Processing Status]
    Q[Document Ready for AI Chat]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> N
    N --> O
    O --> P
    P --> Q
```

## 4. Detailed Workflow

### 4.1 Stage 1 – PDF Upload Initiation

**Actor:** Researcher

**Responsible Service:** Java Spring Boot

The researcher selects a research paper through the Next.js interface.

The frontend sends an upload initiation request to the Java backend.

The Java backend performs the following operations:

1. Validates the user's authentication.
2. Checks workspace access permissions.
3. Validates the filename and declared file size.
4. Creates a new paper record.
5. Generates a unique document identifier.
6. Generates a short-lived presigned upload URL.
7. Returns the upload URL and paper identifier.

**Output:**
- Paper ID
- Upload URL
- Upload expiration information

Initial document status: `PENDING_UPLOAD`.

### 4.2 Stage 2 – PDF Storage

**Actor:** Next.js Frontend

**Responsible Component:** Object Storage

The frontend uploads the selected PDF directly to object storage using the presigned URL.

The original PDF is stored separately from the relational database.

Example object storage structure:

```text
researchmate-storage/
    workspaces/
        workspace-id/
            papers/
                paper-id/
                    original.pdf
```

After successful upload:

1. Object storage confirms the upload.
2. Frontend calls the Java confirmation endpoint.
3. Java verifies the uploaded object exists and matches the expected constraints.
4. Paper status changes to `UPLOADED`.

The original document remains available for future processing and reference.

### 4.3 Stage 3 – Ingestion Job Creation

**Responsible Service:** Java Spring Boot and Python FastAPI

Once the upload is confirmed, Java initiates document processing.

Java sends an internal request to the Python ingestion service.

Example request:

```json
{
  "core_job_id": "job-core-789",
  "paper_id": "paper-123",
  "paper_file_id": "paper-file-001",
  "workspace_id": "workspace-456",
  "uploaded_by": "user-001",
  "file": {
    "storage_provider": "MINIO",
    "bucket": "researchmate-storage",
    "object_key": "workspaces/workspace-456/papers/paper-123/original.pdf",
    "mime_type": "application/pdf",
    "file_size_bytes": 2048000,
    "checksum_sha256": "sha256-checksum"
  }
}
```

Python performs the following operations:

1. Validates the ingestion request.
2. Checks whether the document is already being processed.
3. Creates an ingestion job.
4. Schedules the job for background execution.
5. Returns an acknowledgement to Java.

The document status changes to `QUEUED`.

**Important:** The ingestion API should acknowledge the job rather than waiting for the entire PDF processing pipeline to finish.

### 4.4 Stage 4 – PDF Parsing and Text Extraction

**Responsible Service:** Python AI Backend

The background worker retrieves the original PDF from object storage.

The document parser extracts:

- Document title.
- Authors.
- Abstract.
- Keywords.
- Section headings.
- Main body text.
- References.
- Page-level text.

The parser should preserve page numbers and document structure wherever possible.

Recommended initial libraries:

- PyMuPDF for PDF text extraction.
- GROBID as a future option for academic paper structure and metadata extraction.
- OCR integration for scanned PDFs when required.

**Output:** Structured document content with page and section information.

### 4.5 Stage 5 – Document Chunking

**Responsible Module:** Python Chunking Module

The extracted document text is divided into smaller sections called chunks.

Chunking is necessary because embedding models and LLMs have context limitations, and retrieving smaller relevant passages is generally more efficient than retrieving entire documents.

Initial chunking strategy:

- Chunk size: approximately 800 tokens.
- Chunk overlap: approximately 120 tokens.
- Preserve section boundaries wherever possible.
- Avoid splitting sentences unnecessarily.

These values are initial experimental defaults and will be tuned using retrieval evaluation.

Example:

```text
Paper: LLM Energy Optimization

Chunk 1:
Section: Introduction
Page: 1
Content: Introduction to energy consumption
in large language model inference...

Chunk 2:
Section: Methodology
Page: 3
Content: The proposed optimization technique
reduces computational overhead...
```

Each chunk should maintain metadata:

| Field | Description |
|---|---|
| chunk_id | Unique chunk identifier |
| paper_id | Associated research paper |
| workspace_id | Associated workspace |
| chunk_index | Chunk position |
| page_start | Starting page |
| page_end | Ending page |
| section | Section heading |
| content | Extracted text |

### 4.6 Stage 6 – Embedding Generation

**Responsible Module:** Python Embedding Module

Each document chunk is converted into a numerical vector representation using an embedding model.

The embedding represents the semantic meaning of the text.

Example:

```text
Input:
"Energy consumption during LLM inference."

Embedding Model:
Selected embedding model

Output:
[0.124, -0.231, 0.452, ...]
```

The system generates embeddings for all successfully processed chunks.

The embedding model should be configurable so that different models can be evaluated without redesigning the ingestion architecture.

The selected model name, version and embedding dimensions should be recorded.

### 4.7 Stage 7 – Vector and Chunk Storage

**Responsible Component:** PostgreSQL + pgvector

After embedding generation, the Python service stores the processed information.

The database maintains:

- Document chunk information.
- Vector embeddings.
- Paper relationships.
- Workspace relationships.
- Processing metadata.

Example logical relationship:

```text
Papers
  |
  | 1:N
  |
Document Chunks
  |
  | 1:1
  |
Embeddings
```

Each embedding must remain associated with its original chunk and research paper.

This allows the retrieval system to locate the original paper, page number and section when answering questions.

### 4.8 Stage 8 – Processing Completion

Once all required chunks and embeddings have been stored successfully:

1. Python marks the ingestion job as completed.
2. Paper processing status changes to `COMPLETED`.
3. Java is notified of the processing result.
4. Frontend retrieves the updated document status.
5. The researcher can access the document through AI chat.

**Final Output:** The research paper is successfully indexed and available for retrieval.

## 5. Document Processing State Machine

The document lifecycle is tracked through explicit processing states.

```mermaid
stateDiagram-v2
    [*] --> PENDING_UPLOAD
    PENDING_UPLOAD --> UPLOADING
    UPLOADING --> UPLOADED
    UPLOADING --> FAILED

    UPLOADED --> QUEUED
    QUEUED --> PROCESSING

    PROCESSING --> COMPLETED
    PROCESSING --> FAILED

    FAILED --> QUEUED: Retry
    COMPLETED --> [*]
```

### Status Descriptions

| Status | Description |
|---|---|
| PENDING_UPLOAD | Upload initiated |
| UPLOADING | File upload in progress |
| UPLOADED | Original PDF successfully stored |
| QUEUED | Ingestion job waiting for execution |
| PROCESSING | Document processing in progress |
| COMPLETED | Processing and indexing successful |
| FAILED | Processing failed |

The system should also maintain detailed failure information, retry counts and timestamps separately from the primary status.

## 6. API Communication

The following endpoints align with the canonical API contracts in `docs/api-contracts/`.

### 6.1 Java Backend APIs

**Create Paper & Initiate PDF Upload**

```http
POST /api/v1/workspaces/{workspace_id}/papers
```

Request:

```json
{
  "title": "Research Paper Title",
  "file": {
    "filename": "research-paper.pdf",
    "mime_type": "application/pdf",
    "file_size_bytes": 2048000,
    "checksum_sha256": "sha256-checksum"
  }
}
```

Response (`201 Created`):

```json
{
  "success": true,
  "data": {
    "paper_id": "paper-123",
    "paper_file_id": "paper-file-001",
    "upload": {
      "upload_url": "presigned-upload-url",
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

**Confirm PDF Upload**

```http
POST /api/v1/papers/{paper_id}/files/{paper_file_id}/complete-upload
```

**Get Processing Status**

```http
GET /api/v1/papers/{paper_id}/processing-status
```

Example response:

```json
{
  "success": true,
  "data": {
    "paper_id": "paper-123",
    "paper_file_id": "paper-file-001",
    "status": "PROCESSING",
    "progress": 65,
    "current_stage": "GENERATING_EMBEDDINGS",
    "error": null
  },
  "error": null,
  "request_id": "uuid"
}
```

### 6.2 Python AI Backend APIs

**Initiate Document Ingestion**

```http
POST /internal/v1/ingestion/jobs
```

Request:

```json
{
  "core_job_id": "job-core-789",
  "paper_id": "paper-123",
  "paper_file_id": "paper-file-001",
  "workspace_id": "workspace-456",
  "uploaded_by": "user-001",
  "file": {
    "storage_provider": "MINIO",
    "bucket": "researchmate-storage",
    "object_key": "workspaces/workspace-456/papers/paper-123/original.pdf",
    "mime_type": "application/pdf",
    "file_size_bytes": 2048000,
    "checksum_sha256": "sha256-checksum"
  }
}
```

Response (`202 Accepted`):

```json
{
  "success": true,
  "data": {
    "ai_job_id": "job-789",
    "core_job_id": "job-core-789",
    "status": "QUEUED",
    "created_at": "2026-12-10T08:00:00Z"
  },
  "error": null,
  "request_id": "uuid"
}
```

**Get Ingestion Job Status**

```http
GET /internal/v1/ingestion/jobs/{ai_job_id}
```

**Important:** Internal endpoints must not be exposed directly to public frontend clients. They require service-to-service authentication.

## 7. Database Interactions

The ingestion workflow interacts with the following logical tables.

### 7.1 papers

Stores research paper metadata.

| Column | Description |
|---|---|
| id | Primary key |
| workspace_id | Associated workspace |
| title | Paper title |
| filename | Original filename |
| object_key | Storage location |
| status | Processing status |
| created_at | Creation timestamp |

### 7.2 ingestion_jobs

Stores processing job information.

| Column | Description |
|---|---|
| id | Job identifier |
| paper_id | Associated paper |
| status | Job status |
| retry_count | Number of retries |
| error_message | Failure details |
| started_at | Processing start |
| completed_at | Processing completion |

### 7.3 document_chunks

Stores extracted text chunks.

| Column | Description |
|---|---|
| id | Chunk identifier |
| paper_id | Associated paper |
| workspace_id | Associated workspace |
| chunk_index | Chunk position |
| content | Extracted content |
| page_start | Starting page |
| page_end | Ending page |
| section | Section name |

### 7.4 embeddings

Stores vector representations.

| Column | Description |
|---|---|
| id | Embedding identifier |
| chunk_id | Associated chunk |
| model_name | Embedding model |
| model_version | Model version |
| vector | Vector representation |

The actual relational schema, indexes, vector dimensions and constraints will be defined in the separate database design document.

## 8. Error Handling and Recovery

The system must handle failures at every stage of document ingestion.

| Failure | Handling Strategy |
|---|---|
| Invalid PDF | Reject upload |
| File too large | Reject upload |
| Upload interrupted | Allow upload retry |
| Corrupted PDF | Mark processing as failed |
| Text extraction failure | Record error and allow retry |
| Embedding API unavailable | Retry with backoff |
| Database failure | Retry safe database operations |
| Worker crash | Recover unfinished jobs |
| Duplicate ingestion request | Prevent duplicate processing |

### Retry Strategy

The ingestion worker should support:

- Configurable retry limits.
- Exponential backoff.
- Idempotent job execution.
- Failure logging.
- Recovery of abandoned jobs.

If processing fails after partially storing chunks or embeddings, the system must avoid creating duplicate or inconsistent records during retry.

Document indexing should become visible to retrieval only after the ingestion transaction or publication step has completed successfully.

## 9. Security Considerations

The following security measures must be implemented:

- JWT authentication for public application APIs.
- Workspace-level access validation.
- File type and content validation.
- Maximum file size restrictions.
- Short-lived presigned upload URLs.
- Private object storage.
- Authenticated Java-to-Python communication.
- No direct exposure of internal AI APIs.
- Workspace-level filtering during retrieval.
- Secure storage of API credentials.
- Protection against malicious PDF uploads.

The Python retrieval service must enforce document-level access restrictions using trusted workspace and user authorization context supplied by Java.

## 10. Performance Considerations

Document ingestion can be resource-intensive, particularly when processing large academic papers or multiple uploads simultaneously.

The architecture should support:

- Asynchronous ingestion.
- Batch embedding generation.
- Configurable chunk sizes.
- Bounded worker concurrency.
- Efficient database batch insertion.
- Caching where appropriate.
- Job-level processing metrics.
- Independent scaling of ingestion workers.

The system should track:

- PDF parsing duration.
- Total chunks generated.
- Embedding generation duration.
- Database insertion duration.
- Total ingestion duration.
- Retry and failure rates.

## 11. Future Improvements

Potential future enhancements include:

- OCR for scanned academic papers.
- Advanced academic metadata extraction using GROBID.
- Section-aware semantic chunking.
- Table and figure extraction.
- Citation and reference extraction.
- Duplicate paper detection using document hashes.
- Incremental re-indexing.
- Multiple embedding model support.
- Distributed ingestion workers.
- Message broker integration.

These enhancements will be implemented as the system evolves.

## 12. Conclusion

The PDF Upload and Document Ingestion Workflow establishes the foundation for ResearchMate's RAG capabilities.

The Java backend manages application-level validation and document coordination, while the Python AI backend handles document parsing, chunking, embedding generation and indexing.

PostgreSQL with pgvector stores searchable document representations, while object storage maintains the original research papers.

This workflow ensures that uploaded research documents are securely processed, indexed and made available for evidence-backed AI-powered research assistance.

---

**Document Status:** Initial Workflow Design  
**Project:** ResearchMate  
**Architecture Version:** 1.0