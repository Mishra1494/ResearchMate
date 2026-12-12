# 01 – Core Database Design

## ResearchMate – AI Research Paper Assistant

**Document:** Core Database Design  
**Database:** PostgreSQL  
**Schema:** `core_schema`  
**Database Owner:** Java Spring Boot Backend  
**Migration Tool:** Flyway  
**Status:** Proposed Design

---

# 1. Overview

This document defines the core relational database design for ResearchMate.

The core database manages application-level data, including:

- User accounts and authentication.
- Workspaces and membership.
- Research paper metadata and PDF references.
- Conversations and messages.
- Literature review projects.
- AI processing job coordination.
- User preferences, usage tracking, and auditing.

The database is designed around a shared paper library and workspace-based collaboration.

## 1.1 Database Technology

| Component | Technology |
|---|---|
| Database | PostgreSQL |
| Database schema | `core_schema` |
| Primary key | UUID |
| Migration | Flyway |
| Java ORM | Spring Data JPA / Hibernate |
| Timestamp | TIMESTAMPTZ |
| Flexible metadata | JSONB |

## 1.2 Database Ownership

The Java Core Backend exclusively owns `core_schema`.

The Python AI Service must not directly modify tables belonging to this schema.

| Service | Responsibility |
|---|---|
| Java Core Backend | Owns application data and business transactions |
| Python AI Service | Owns document-processing and AI-related data in `ai_schema` |
| Frontend | Accesses data through Java APIs |

Java and Python communicate through authenticated internal APIs.

---

# 2. Database Design Principles

The following principles guide the database structure.

1. **Normalization:** Avoid unnecessary duplication of user, workspace, and paper information.
2. **Referential Integrity:** Use foreign keys to maintain valid relationships.
3. **Shared Paper Library:** Store a paper once and associate it with multiple workspaces.
4. **Workspace Isolation:** Enforce workspace membership and authorization before accessing workspace resources.
5. **Version Management:** Preserve previous PDF versions instead of overwriting them.
6. **Citation Traceability:** Store evidence snapshots and stable references to AI-generated source chunks.
7. **Auditability:** Record important user and system activities.
8. **Independent Service Ownership:** Keep Java-owned and Python-owned database responsibilities separate.

---

# 3. Database Schema Organization

Initially, ResearchMate uses one PostgreSQL database with logically separated schemas.

```text
researchmate_db
│
├── core_schema
│   │
│   ├── Identity & Authentication
│   ├── Workspace Management
│   ├── Paper Management
│   ├── Conversations & Chat
│   ├── Literature Reviews
│   ├── Job Orchestration
│   └── Usage & Auditing
│
└── ai_schema
    │
    ├── Documents
    ├── Document Chunks
    ├── Embeddings
    ├── Retrieval Metadata
    ├── Knowledge Graph
    └── AI Processing Data
```

**Important:** The `ai_schema` is owned by the Python AI Service and will be documented separately.

---

# 4. Core Database Modules

The core database contains 27 primary tables organized into seven modules.

| Module | Tables | Count |
|---|---|---:|
| Identity & Authentication | users, user_identities, refresh_tokens, roles, user_roles | 5 |
| Workspace Management | workspaces, workspace_members, workspace_invitations | 3 |
| Research Paper Management | papers, paper_authors, paper_files, workspace_papers, tags, paper_tags | 6 |
| Conversations & Chat | conversations, messages, message_citations, message_feedback | 4 |
| Literature Reviews | literature_reviews, review_papers, review_sections, review_citations | 4 |
| Job Orchestration | processing_jobs, job_events | 2 |
| Usage & Auditing | user_preferences, usage_events, audit_logs | 3 |
| **Total** | | **27** |

---

# 5. Identity & Authentication

This module manages user accounts, authentication providers, sessions, and application roles.

ResearchMate supports:

- Email and password authentication.
- Google OAuth authentication.
- Multiple authentication identities associated with one user account.

## 5.1 `users`

Stores the primary information for every ResearchMate user.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Unique user identifier |
| email | VARCHAR(255) | UNIQUE, NOT NULL | Normalized email address |
| full_name | VARCHAR(150) | NOT NULL | User's display name |
| profile_image_url | TEXT | NULL | Profile image reference |
| email_verified | BOOLEAN | DEFAULT FALSE | Email verification status |
| account_status | VARCHAR(30) | NOT NULL | Account status |
| created_at | TIMESTAMPTZ | NOT NULL | Account creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |
| deleted_at | TIMESTAMPTZ | NULL | Soft deletion timestamp |

**Responsibilities:**
- Represents one canonical user account.
- Connects authentication identities to a user.
- Acts as the owner of user-created workspaces and resources.

Suggested account statuses:

`ACTIVE`, `SUSPENDED`, `PENDING_VERIFICATION`, `DELETED`

**Important:** Store normalized emails consistently, for example by trimming whitespace and applying lowercase normalization before persistence.

## 5.2 `user_identities`

Stores authentication identities linked to a canonical user account.

A user can authenticate using multiple providers.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Identity identifier |
| user_id | UUID | FK → users.id | Associated user |
| provider | VARCHAR(30) | NOT NULL | Authentication provider |
| provider_subject | VARCHAR(255) | NOT NULL | Provider's stable user identifier |
| password_hash | TEXT | NULL | Password hash for local authentication |
| created_at | TIMESTAMPTZ | NOT NULL | Identity creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |

Suggested providers:

- `LOCAL`
- `GOOGLE`

**Constraints:**
- UNIQUE (`provider`, `provider_subject`)
- A local identity must contain a password hash.
- A Google identity does not require a password hash.

Password hashing should use a secure password hashing algorithm such as Argon2id or BCrypt.

**Account linking:** Do not automatically link accounts merely because an OAuth email matches an existing email. Require verified ownership or an authenticated account-linking flow.

## 5.3 `refresh_tokens`

Stores hashed refresh tokens used to maintain authenticated sessions.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Token record identifier |
| user_id | UUID | FK → users.id | Associated user |
| token_hash | TEXT | UNIQUE, NOT NULL | Hashed refresh token |
| token_family_id | UUID | NOT NULL | Token rotation family |
| device_info | JSONB | NULL | Device and client information |
| ip_address | INET | NULL | Client IP address |
| expires_at | TIMESTAMPTZ | NOT NULL | Expiration time |
| revoked_at | TIMESTAMPTZ | NULL | Revocation time |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

**Responsibilities:**
- Maintains refresh-token sessions.
- Supports token rotation.
- Supports session revocation and expiration.
- Helps detect refresh-token reuse.

Never store raw refresh tokens.

## 5.4 `roles`

Defines application-level roles.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Role identifier |
| name | VARCHAR(50) | UNIQUE, NOT NULL | Role name |
| description | TEXT | NULL | Role description |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

Initial roles:

- `USER`
- `ADMIN`

Workspace-specific roles are managed separately through `workspace_members`.

## 5.5 `user_roles`

Connects users with application-level roles.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| user_id | UUID | FK → users.id | User identifier |
| role_id | UUID | FK → roles.id | Role identifier |
| assigned_at | TIMESTAMPTZ | NOT NULL | Assignment time |

**Primary Key:** (`user_id`, `role_id`)

This supports assigning multiple application-level roles to a user.

---

# 6. Workspace Management

Workspaces are the primary collaboration boundary in ResearchMate.

Users can create workspaces, invite collaborators, organize research papers, and share conversations.

## 6.1 `workspaces`

Stores workspace information.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Workspace identifier |
| name | VARCHAR(150) | NOT NULL | Workspace name |
| description | TEXT | NULL | Workspace description |
| owner_id | UUID | FK → users.id | Workspace owner |
| visibility | VARCHAR(20) | NOT NULL | Workspace visibility |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |
| deleted_at | TIMESTAMPTZ | NULL | Soft deletion timestamp |

Suggested visibility:

- `PRIVATE`
- `PUBLIC`

**Default:** `PRIVATE`

Public workspace access, if enabled in a future release, must follow an explicit authorization policy.

## 6.2 `workspace_members`

Stores workspace membership and workspace-level permissions.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Membership identifier |
| workspace_id | UUID | FK → workspaces.id | Workspace identifier |
| user_id | UUID | FK → users.id | Member identifier |
| role | VARCHAR(30) | NOT NULL | Workspace role |
| joined_at | TIMESTAMPTZ | NOT NULL | Membership date |

**Constraint:** UNIQUE (`workspace_id`, `user_id`)

Initial workspace roles:

| Role | Permissions |
|---|---|
| OWNER | Full workspace control |
| ADMIN | Manage members and workspace resources |
| EDITOR | Upload papers, manage research, create reviews |
| VIEWER | Read papers, conversations, and reviews |

Every workspace operation must verify the user's membership and permissions.

## 6.3 `workspace_invitations`

Stores invitations sent to users who may join a workspace.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Invitation identifier |
| workspace_id | UUID | FK → workspaces.id | Target workspace |
| invited_by | UUID | FK → users.id | Inviting user |
| invited_email | VARCHAR(255) | NOT NULL | Invitee email |
| role | VARCHAR(30) | NOT NULL | Proposed workspace role |
| invitation_token_hash | TEXT | UNIQUE, NOT NULL | Hashed invitation token |
| status | VARCHAR(30) | NOT NULL | Invitation status |
| expires_at | TIMESTAMPTZ | NOT NULL | Expiration time |
| accepted_at | TIMESTAMPTZ | NULL | Acceptance time |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

Suggested statuses:

`PENDING`, `ACCEPTED`, `REJECTED`, `EXPIRED`, `REVOKED`

---

# 7. Research Paper Management

This module manages the shared research paper library, paper metadata, PDF files, workspace associations, and tags.

## 7.1 Shared Paper Library Concept

ResearchMate uses a shared paper record model.

A paper is stored once in the global `papers` table and can be associated with multiple workspaces through `workspace_papers`.

```text
                 papers
                   |
          +--------+--------+
          |                 |
    workspace_papers   paper_files
          |
     +----+----+
     |         |
 Workspace A  Workspace B
```

The shared record does not mean unrestricted access.

A user must have permission to access a paper through an authorized workspace association or an explicitly implemented sharing policy.

## 7.2 `papers`

Stores global research paper metadata.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Paper identifier |
| title | TEXT | NOT NULL | Paper title |
| abstract | TEXT | NULL | Paper abstract |
| doi | VARCHAR(255) | NULL | Digital Object Identifier |
| publication_year | INTEGER | NULL | Publication year |
| journal | VARCHAR(255) | NULL | Journal or conference |
| publisher | VARCHAR(255) | NULL | Publisher name |
| paper_type | VARCHAR(50) | NULL | Research paper type |
| language | VARCHAR(50) | NULL | Paper language |
| metadata | JSONB | NULL | Additional metadata |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |
| deleted_at | TIMESTAMPTZ | NULL | Soft deletion timestamp |

**Responsibilities:**
- Stores common paper metadata.
- Avoids duplicating paper information across workspaces.
- Provides the central identity for paper files, authors, and citations.

**Deduplication strategy:**

Use the following matching order:

1. Normalized DOI, when available.
2. SHA-256 checksum of the uploaded file.
3. Title, publication year, and author similarity as a candidate match.

Do not automatically merge papers based only on similar titles.

Different editions or published versions must not be blindly merged. A user should be able to review uncertain matches.

## 7.3 `paper_authors`

Stores authors associated with research papers.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Author record identifier |
| paper_id | UUID | FK → papers.id | Associated paper |
| author_name | VARCHAR(255) | NOT NULL | Author name |
| affiliation | VARCHAR(255) | NULL | Author affiliation |
| orcid | VARCHAR(50) | NULL | ORCID identifier |
| author_order | INTEGER | NOT NULL | Author position |

**Constraint:** UNIQUE (`paper_id`, `author_order`)

The author order preserves the original ordering of authors in the publication.

## 7.4 `paper_files`

Stores references to uploaded PDF files and their versions.

The actual PDF binary is stored in MinIO or another S3-compatible object storage system, not inside PostgreSQL.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | File identifier |
| paper_id | UUID | FK → papers.id | Associated paper |
| uploaded_by | UUID | FK → users.id | Uploading user |
| storage_provider | VARCHAR(50) | NOT NULL | Storage provider |
| storage_bucket | VARCHAR(255) | NOT NULL | Storage bucket |
| storage_key | TEXT | UNIQUE, NOT NULL | Object storage key |
| original_filename | VARCHAR(255) | NOT NULL | Original filename |
| mime_type | VARCHAR(100) | NOT NULL | File MIME type |
| file_size_bytes | BIGINT | NOT NULL | File size |
| checksum_sha256 | CHAR(64) | NOT NULL | File checksum |
| version | INTEGER | NOT NULL | File version |
| is_active | BOOLEAN | DEFAULT TRUE | Current active version |
| supersedes_file_id | UUID | FK → paper_files.id, NULL | Previous version |
| upload_status | VARCHAR(30) | NOT NULL | Upload status |
| created_at | TIMESTAMPTZ | NOT NULL | Upload time |

Suggested upload statuses:

`PENDING_UPLOAD`, `UPLOADED`, `VERIFIED`, `FAILED`, `DELETED`

**Versioning rules:**
- A paper can have multiple PDF versions.
- Only one version should be active at a time.
- Previous versions remain available for historical citation references.
- Replacing a PDF creates a new `paper_files` record.
- Do not overwrite the previous object storage key.

Use a partial unique index to enforce one active file per paper:

`UNIQUE (paper_id) WHERE is_active = TRUE`

The index must also account for the intended lifecycle of soft-deleted or inactive records.

## 7.5 `workspace_papers`

Connects shared paper records to workspaces.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| workspace_id | UUID | FK → workspaces.id | Workspace identifier |
| paper_id | UUID | FK → papers.id | Paper identifier |
| added_by | UUID | FK → users.id | User who added the paper |
| added_at | TIMESTAMPTZ | NOT NULL | Association creation time |
| status | VARCHAR(30) | NOT NULL | Association status |

**Primary Key:** (`workspace_id`, `paper_id`)

This table allows the same paper to be used in multiple workspaces without duplicating its metadata or PDF storage.

Removing a paper from one workspace should remove or deactivate only that workspace association.

It must not automatically delete the global paper record or its PDF.

## 7.6 `tags`

Stores workspace-specific tags.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Tag identifier |
| workspace_id | UUID | FK → workspaces.id | Associated workspace |
| name | VARCHAR(100) | NOT NULL | Tag name |
| color | VARCHAR(20) | NULL | Display color |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |

**Constraint:** UNIQUE (`workspace_id`, `name`)

Tags are workspace-specific to prevent unrelated workspaces from sharing tag definitions unintentionally.

## 7.7 `paper_tags`

Connects workspace papers with workspace-specific tags.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| workspace_id | UUID | NOT NULL | Workspace identifier |
| paper_id | UUID | NOT NULL | Paper identifier |
| tag_id | UUID | NOT NULL | Tag identifier |
| created_at | TIMESTAMPTZ | NOT NULL | Assignment time |

**Primary Key:** (`workspace_id`, `paper_id`, `tag_id`)

Use composite foreign keys to ensure:

- The paper is associated with the specified workspace.
- The tag belongs to that same workspace.

---

# 8. Conversations & Chat

ResearchMate uses workspace-based conversations.

Conversation history is shared with authorized workspace members rather than being private to the individual who created the conversation.

## 8.1 `conversations`

Stores conversation sessions.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Conversation identifier |
| workspace_id | UUID | FK → workspaces.id | Associated workspace |
| created_by | UUID | FK → users.id | Conversation creator |
| title | VARCHAR(255) | NULL | Conversation title |
| status | VARCHAR(30) | NOT NULL | Conversation status |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last activity time |
| archived_at | TIMESTAMPTZ | NULL | Archive timestamp |

Suggested statuses:

`ACTIVE`, `ARCHIVED`

**Important:** Every conversation must belong to a workspace.

## 8.2 `messages`

Stores user messages and AI-generated responses.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Message identifier |
| conversation_id | UUID | FK → conversations.id | Associated conversation |
| parent_message_id | UUID | FK → messages.id, NULL | Parent message |
| sender_id | UUID | FK → users.id, NULL | User sender |
| role | VARCHAR(30) | NOT NULL | Message role |
| content | TEXT | NOT NULL | Message content |
| content_type | VARCHAR(30) | NOT NULL | Content format |
| sequence_number | INTEGER | NOT NULL | Message ordering |
| status | VARCHAR(30) | NOT NULL | Processing status |
| model_provider | VARCHAR(100) | NULL | LLM provider |
| model_name | VARCHAR(150) | NULL | Model identifier |
| token_usage | JSONB | NULL | Token usage information |
| metadata | JSONB | NULL | Additional response metadata |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| completed_at | TIMESTAMPTZ | NULL | Completion time |

Suggested roles:

`USER`, `ASSISTANT`, `SYSTEM`

Suggested statuses:

`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`

**Design considerations:**
- `sender_id` is populated for user messages.
- Assistant messages may have a null `sender_id`.
- `sequence_number` maintains message ordering.
- `parent_message_id` supports message branching and follow-up relationships.
- Model information provides traceability when different LLMs are used.

**Constraint:** UNIQUE (`conversation_id`, `sequence_number`)

## 8.3 `message_citations`

Stores evidence citations associated with AI-generated messages.

Citation traceability is a core feature of ResearchMate.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Citation identifier |
| message_id | UUID | FK → messages.id | Associated message |
| paper_id | UUID | FK → papers.id | Cited paper |
| paper_file_id | UUID | FK → paper_files.id | Specific PDF version |
| source_chunk_id | UUID | External AI reference | AI-owned chunk identifier |
| citation_number | INTEGER | NOT NULL | Citation number in response |
| page_number | INTEGER | NULL | PDF page number |
| section_title | VARCHAR(255) | NULL | Source section |
| evidence_text | TEXT | NOT NULL | Evidence snapshot |
| created_at | TIMESTAMPTZ | NOT NULL | Citation creation time |

**Important:**
- `source_chunk_id` is an external reference owned by the Python AI Service.
- Do not create a foreign key to a Python-owned table.
- `evidence_text` preserves the cited passage at the time of response generation.
- `paper_file_id` identifies the exact PDF version used for the citation.

This ensures that citations remain understandable even if a document is reprocessed or its embeddings are regenerated.

## 8.4 `message_feedback`

Stores user feedback on AI-generated responses.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Feedback identifier |
| message_id | UUID | FK → messages.id | Associated message |
| user_id | UUID | FK → users.id | Feedback provider |
| rating | VARCHAR(20) | NOT NULL | Feedback rating |
| comment | TEXT | NULL | Optional feedback |
| created_at | TIMESTAMPTZ | NOT NULL | Feedback time |

Suggested ratings:

`POSITIVE`, `NEGATIVE`

**Constraint:** UNIQUE (`message_id`, `user_id`)

---

# 9. Literature Review Management

This module manages structured literature review projects and their generated content.

A literature review can analyze multiple research papers from a workspace.

## 9.1 `literature_reviews`

Stores literature review projects.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Review identifier |
| workspace_id | UUID | FK → workspaces.id | Associated workspace |
| created_by | UUID | FK → users.id | Review creator |
| title | VARCHAR(255) | NOT NULL | Review title |
| research_question | TEXT | NOT NULL | Research question |
| instructions | TEXT | NULL | Additional user instructions |
| status | VARCHAR(30) | NOT NULL | Review status |
| output_format | VARCHAR(30) | NOT NULL | Output format |
| result_storage_key | TEXT | NULL | Generated document reference |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |
| completed_at | TIMESTAMPTZ | NULL | Completion time |

Suggested statuses:

`DRAFT`, `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`

Suggested output formats:

`PDF`, `DOCX`, `MARKDOWN`

## 9.2 `review_papers`

Connects literature reviews with the research papers included in the analysis.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Review-paper association |
| review_id | UUID | FK → literature_reviews.id | Review identifier |
| paper_id | UUID | FK → papers.id | Paper identifier |
| paper_file_id | UUID | FK → paper_files.id | Selected PDF version |
| added_at | TIMESTAMPTZ | NOT NULL | Association time |

**Constraint:** UNIQUE (`review_id`, `paper_id`)

The selected PDF version must be preserved so that the review can be traced to the source documents used during analysis.

## 9.3 `review_sections`

Stores individual sections of a generated literature review.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Section identifier |
| review_id | UUID | FK → literature_reviews.id | Associated review |
| parent_section_id | UUID | FK → review_sections.id, NULL | Parent section |
| title | VARCHAR(255) | NOT NULL | Section title |
| content | TEXT | NULL | Generated section content |
| section_order | INTEGER | NOT NULL | Display order |
| metadata | JSONB | NULL | Additional section information |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |

Possible sections:

- Introduction
- Background
- Thematic Analysis
- Methodology Comparison
- Results and Findings
- Research Limitations
- Potential Research Gaps
- Conclusion

**Constraint:** UNIQUE (`review_id`, `section_order`)

## 9.4 `review_citations`

Stores citations used in generated literature review sections.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Citation identifier |
| review_section_id | UUID | FK → review_sections.id | Associated section |
| paper_id | UUID | FK → papers.id | Cited paper |
| paper_file_id | UUID | FK → paper_files.id | Specific PDF version |
| source_chunk_id | UUID | External AI reference | AI-owned chunk identifier |
| citation_number | INTEGER | NOT NULL | Citation number |
| page_number | INTEGER | NULL | Source page |
| section_title | VARCHAR(255) | NULL | Source section |
| evidence_text | TEXT | NOT NULL | Evidence snapshot |
| created_at | TIMESTAMPTZ | NOT NULL | Citation creation time |

**Important:** Literature review citations follow the same evidence-traceability principle as chat citations.

Research gaps should be presented as potential gaps in the analyzed literature, not definitive claims of research novelty without broader literature verification.

---

# 10. Job Orchestration

ResearchMate performs expensive operations asynchronously.

Examples:

- PDF parsing.
- Document chunking.
- Embedding generation.
- Knowledge graph construction.
- Literature review generation.

Java maintains application-level job coordination, while Python owns the internal AI processing workflow.

## 10.1 `processing_jobs`

Stores application-level records of asynchronous processing jobs.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Core job identifier |
| workspace_id | UUID | FK → workspaces.id, NULL | Associated workspace |
| requested_by | UUID | FK → users.id | Requesting user |
| job_type | VARCHAR(50) | NOT NULL | Processing operation |
| resource_type | VARCHAR(50) | NOT NULL | Related resource type |
| resource_id | UUID | NOT NULL | Related resource identifier |
| ai_job_id | UUID | NULL | Python AI job identifier |
| idempotency_key | VARCHAR(255) | NOT NULL | Duplicate request prevention |
| status | VARCHAR(30) | NOT NULL | Job status |
| progress | INTEGER | DEFAULT 0 | Progress percentage |
| error_code | VARCHAR(100) | NULL | Error identifier |
| error_message | TEXT | NULL | Error description |
| created_at | TIMESTAMPTZ | NOT NULL | Creation time |
| started_at | TIMESTAMPTZ | NULL | Start time |
| completed_at | TIMESTAMPTZ | NULL | Completion time |

Suggested job types:

`PDF_INGESTION`, `LITERATURE_REVIEW`, `KNOWLEDGE_GRAPH`

Suggested statuses:

`QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED`, `CANCELLED`

**Responsibilities:**
- Tracks the job from the application's perspective.
- Connects a job to its workspace and requesting user.
- Stores the corresponding Python AI job identifier.
- Supports retries and duplicate-request prevention.

Use an appropriate unique constraint for the idempotency key, scoped to the requesting user or the intended operation.

The Python service maintains detailed internal processing states in its own database.

## 10.2 `job_events`

Stores important job lifecycle events.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Event identifier |
| job_id | UUID | FK → processing_jobs.id | Associated job |
| event_type | VARCHAR(50) | NOT NULL | Event type |
| message | TEXT | NULL | Event description |
| progress | INTEGER | NULL | Progress percentage |
| metadata | JSONB | NULL | Additional event information |
| created_at | TIMESTAMPTZ | NOT NULL | Event time |

Example events:

- `JOB_CREATED`
- `JOB_QUEUED`
- `PROCESSING_STARTED`
- `PARSING_COMPLETED`
- `EMBEDDING_COMPLETED`
- `PROCESSING_FAILED`
- `JOB_COMPLETED`

This table supports job history, debugging, and progress reporting.

---

# 11. Usage & Auditing

This module manages user preferences, usage tracking, and important system activities.

## 11.1 `user_preferences`

Stores user-specific application preferences.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| user_id | UUID | PK, FK → users.id | User identifier |
| theme | VARCHAR(20) | DEFAULT 'SYSTEM' | UI theme |
| language | VARCHAR(20) | DEFAULT 'en' | Preferred language |
| timezone | VARCHAR(100) | NULL | User timezone |
| notification_settings | JSONB | NULL | Notification preferences |
| preferences | JSONB | NULL | Additional preferences |
| updated_at | TIMESTAMPTZ | NOT NULL | Last update time |

Suggested themes:

`LIGHT`, `DARK`, `SYSTEM`

## 11.2 `usage_events`

Stores usage events for tracking application consumption.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Usage event identifier |
| user_id | UUID | FK → users.id | Associated user |
| workspace_id | UUID | FK → workspaces.id, NULL | Associated workspace |
| event_type | VARCHAR(100) | NOT NULL | Usage category |
| resource_type | VARCHAR(50) | NULL | Related resource |
| resource_id | UUID | NULL | Related resource identifier |
| quantity | NUMERIC(15,4) | DEFAULT 1 | Measured quantity |
| unit | VARCHAR(30) | NULL | Measurement unit |
| metadata | JSONB | NULL | Additional usage details |
| created_at | TIMESTAMPTZ | NOT NULL | Event time |

Example event types:

- `PDF_UPLOAD`
- `AI_QUERY`
- `EMBEDDING_GENERATION`
- `LITERATURE_REVIEW_GENERATION`
- `TOKEN_CONSUMPTION`

This table can later support usage limits, subscription plans, and billing calculations.

## 11.3 `audit_logs`

Stores important user and system actions.

| Column | Data Type | Constraints | Description |
|---|---|---|---|
| id | UUID | PK | Audit record identifier |
| actor_user_id | UUID | FK → users.id, NULL | User performing the action |
| workspace_id | UUID | FK → workspaces.id, NULL | Related workspace |
| action | VARCHAR(100) | NOT NULL | Performed action |
| resource_type | VARCHAR(50) | NULL | Resource category |
| resource_id | UUID | NULL | Resource identifier |
| ip_address | INET | NULL | Request IP |
| metadata | JSONB | NULL | Additional audit details |
| created_at | TIMESTAMPTZ | NOT NULL | Action time |

Example actions:

- `USER_LOGIN`
- `WORKSPACE_CREATED`
- `MEMBER_INVITED`
- `MEMBER_REMOVED`
- `PAPER_UPLOADED`
- `PAPER_REMOVED`
- `LITERATURE_REVIEW_CREATED`
- `WORKSPACE_DELETED`

Audit logs should be append-oriented and protected against unauthorized modification.

---

# 12. Entity Relationships

The following diagram represents the primary relationships between the core database tables.

```mermaid
erDiagram
    users ||--o{ user_identities : has
    users ||--o{ refresh_tokens : owns
    users ||--o{ user_roles : assigned
    roles ||--o{ user_roles : contains

    users ||--o{ workspaces : owns
    workspaces ||--o{ workspace_members : contains
    users ||--o{ workspace_members : joins
    workspaces ||--o{ workspace_invitations : sends

    papers ||--o{ paper_authors : has
    papers ||--o{ paper_files : contains
    papers ||--o{ workspace_papers : associated
    workspaces ||--o{ workspace_papers : contains

    workspaces ||--o{ tags : defines
    tags ||--o{ paper_tags : assigned
    workspace_papers ||--o{ paper_tags : tagged

    workspaces ||--o{ conversations : contains
    users ||--o{ conversations : creates
    conversations ||--o{ messages : contains
    messages ||--o{ message_citations : references
    messages ||--o{ message_feedback : receives

    workspaces ||--o{ literature_reviews : contains
    literature_reviews ||--o{ review_papers : analyzes
    literature_reviews ||--o{ review_sections : contains
    review_sections ||--o{ review_citations : references

    workspaces ||--o{ processing_jobs : tracks
    processing_jobs ||--o{ job_events : generates

    users ||--o{ usage_events : generates
    users ||--o| user_preferences : configures
    users ||--o{ audit_logs : performs
```

**Note:** The diagram shows primary relationships. Some additional foreign keys, such as citation references to papers and PDF versions, are defined in the table specifications.

---

# 13. Important Database Constraints

The following constraints should be implemented to preserve data integrity.

| Table | Constraint |
|---|---|
| users | Unique normalized email |
| user_identities | Unique provider + provider_subject |
| user_roles | Unique user_id + role_id |
| workspace_members | Unique workspace_id + user_id |
| workspace_invitations | Unique invitation token hash |
| paper_files | Unique storage_key |
| paper_files | One active file per paper |
| workspace_papers | Composite primary key |
| tags | Unique workspace_id + name |
| paper_tags | Composite primary key |
| conversations | Workspace association required |
| messages | Unique conversation_id + sequence_number |
| message_citations | Valid message and paper references |
| message_feedback | Unique message_id + user_id |
| review_papers | Unique review_id + paper_id |
| review_sections | Unique review_id + section_order |

Additional validation:

- File size must be greater than zero.
- Progress must be between 0 and 100.
- Publication year must be within an acceptable range.
- Token expiration must be later than token creation.
- Workspace owners must have an active membership.
- A paper tag must belong to the same workspace as its paper association.

---

# 14. Indexing Strategy

Indexes should be created for frequently queried columns and foreign keys.

## 14.1 Identity & Authentication

```sql
CREATE UNIQUE INDEX idx_users_email
ON core_schema.users (email);

CREATE INDEX idx_user_identities_user_id
ON core_schema.user_identities (user_id);

CREATE INDEX idx_refresh_tokens_user_id
ON core_schema.refresh_tokens (user_id);
```

## 14.2 Workspace Management

```sql
CREATE INDEX idx_workspace_members_user_id
ON core_schema.workspace_members (user_id);

CREATE INDEX idx_workspace_members_workspace_id
ON core_schema.workspace_members (workspace_id);

CREATE INDEX idx_workspace_invitations_email
ON core_schema.workspace_invitations (invited_email);
```

## 14.3 Research Paper Management

```sql
CREATE INDEX idx_papers_title
ON core_schema.papers
USING GIN (to_tsvector('english', title));

CREATE INDEX idx_papers_doi
ON core_schema.papers (doi)
WHERE doi IS NOT NULL;

CREATE INDEX idx_paper_files_paper_id
ON core_schema.paper_files (paper_id);

CREATE INDEX idx_workspace_papers_paper_id
ON core_schema.workspace_papers (paper_id);

CREATE INDEX idx_workspace_papers_workspace_id
ON core_schema.workspace_papers (workspace_id);

CREATE UNIQUE INDEX idx_paper_files_active
ON core_schema.paper_files (paper_id)
WHERE is_active = TRUE;
```

The title index supports basic full-text title searches. More comprehensive search can be implemented separately.

## 14.4 Conversations & Chat

```sql
CREATE INDEX idx_conversations_workspace_id
ON core_schema.conversations (workspace_id);

CREATE INDEX idx_messages_conversation_id
ON core_schema.messages (conversation_id);

CREATE INDEX idx_messages_created_at
ON core_schema.messages (created_at);

CREATE INDEX idx_message_citations_message_id
ON core_schema.message_citations (message_id);
```

## 14.5 Literature Reviews

```sql
CREATE INDEX idx_literature_reviews_workspace_id
ON core_schema.literature_reviews (workspace_id);

CREATE INDEX idx_review_papers_review_id
ON core_schema.review_papers (review_id);

CREATE INDEX idx_review_sections_review_id
ON core_schema.review_sections (review_id);
```

## 14.6 Job Orchestration

```sql
CREATE INDEX idx_processing_jobs_status
ON core_schema.processing_jobs (status);

CREATE INDEX idx_processing_jobs_requested_by
ON core_schema.processing_jobs (requested_by);

CREATE INDEX idx_job_events_job_id
ON core_schema.job_events (job_id);
```

## 14.7 Usage & Auditing

```sql
CREATE INDEX idx_usage_events_user_id_created_at
ON core_schema.usage_events (user_id, created_at);

CREATE INDEX idx_audit_logs_workspace_id_created_at
ON core_schema.audit_logs (workspace_id, created_at);
```

These indexes are an initial baseline. Query plans and actual application workloads should determine future indexing changes.

---

# 15. Data Ownership & Access Rules

Database relationships alone do not provide application-level authorization.

Java must enforce the following access rules.

| Resource | Access Rule |
|---|---|
| User account | Users can access their own account |
| Workspace | Only authorized members can access private workspaces |
| Workspace members | OWNER and ADMIN can manage membership |
| Papers | Access through an authorized workspace association |
| Paper files | Access requires authorization to the associated paper |
| Conversations | Authorized workspace members can read shared history |
| Messages | Access follows conversation and workspace permissions |
| Literature reviews | Access follows workspace membership and permissions |
| Processing jobs | Access restricted to authorized users and relevant workspace members |
| Audit logs | Restricted to authorized administrators |

## 15.1 Workspace Permission Matrix

| Operation | OWNER | ADMIN | EDITOR | VIEWER |
|---|---:|---:|---:|---:|
| View workspace | Yes | Yes | Yes | Yes |
| View papers | Yes | Yes | Yes | Yes |
| Upload papers | Yes | Yes | Yes | No |
| Remove workspace paper | Yes | Yes | Yes | No |
| Invite members | Yes | Yes | No | No |
| Manage members | Yes | Yes | No | No |
| Create conversations | Yes | Yes | Yes | No |
| Read conversations | Yes | Yes | Yes | Yes |
| Generate literature review | Yes | Yes | Yes | No |
| Delete workspace | Yes | No | No | No |

The backend must validate permissions on every relevant API request.

Do not rely on frontend controls to enforce access restrictions.

---

# 16. Data Deletion & Retention Strategy

ResearchMate must avoid deleting shared resources that are still referenced by other workspaces.

## 16.1 Removing a Paper from a Workspace

When a user removes a paper:

1. Verify workspace membership and removal permission.
2. Remove or deactivate the `workspace_papers` association.
3. Preserve the global `papers` record.
4. Preserve PDF files if other workspaces still reference the paper.
5. Preserve historical citation references according to the retention policy.

## 16.2 Deleting a Paper Globally

A global paper record should only be removed when:

- No workspace associations remain.
- No retained review or citation records require it.
- The retention policy permits deletion.
- Any dependent object-storage files have been safely handled.

Use a background cleanup process for orphaned files rather than deleting storage objects immediately during an API request.

## 16.3 User and Workspace Deletion

Use soft deletion for accounts and workspaces where appropriate.

Hard deletion should be a controlled process that considers:

- Legal and privacy requirements.
- Workspace ownership transfer.
- Shared resources.
- Citation history.
- Object-storage cleanup.
- Audit and retention requirements.

---

# 17. Database Migration Strategy

Flyway manages all Java-owned database migrations.

Migration files are maintained inside the Java Core Backend.

Suggested structure:

```text
backend/
└── core/
    └── src/
        └── main/
            └── resources/
                └── db/
                    └── migration/
                        ├── V1__create_core_schema.sql
                        ├── V2__create_identity_tables.sql
                        ├── V3__create_workspace_tables.sql
                        ├── V4__create_paper_tables.sql
                        ├── V5__create_conversation_tables.sql
                        ├── V6__create_literature_review_tables.sql
                        ├── V7__create_job_tables.sql
                        ├── V8__create_usage_audit_tables.sql
                        └── V9__create_indexes_and_constraints.sql
```

Migration naming convention:

`V{version}__{description}.sql`

Rules:

1. Never modify an already-applied migration.
2. Add a new migration for schema changes.
3. Use explicit foreign keys and constraints.
4. Review indexes before applying them to production.
5. Keep Java and Python migrations independent.
6. Use separate database credentials and schema permissions.

Python uses Alembic for the AI-owned `ai_schema`.

---

# 18. Final Table Inventory

The following table summarizes the complete core database.

| No. | Table | Module |
|---:|---|---|
| 1 | users | Identity |
| 2 | user_identities | Identity |
| 3 | refresh_tokens | Identity |
| 4 | roles | Identity |
| 5 | user_roles | Identity |
| 6 | workspaces | Workspace |
| 7 | workspace_members | Workspace |
| 8 | workspace_invitations | Workspace |
| 9 | papers | Paper Management |
| 10 | paper_authors | Paper Management |
| 11 | paper_files | Paper Management |
| 12 | workspace_papers | Paper Management |
| 13 | tags | Paper Management |
| 14 | paper_tags | Paper Management |
| 15 | conversations | Chat |
| 16 | messages | Chat |
| 17 | message_citations | Chat |
| 18 | message_feedback | Chat |
| 19 | literature_reviews | Literature Review |
| 20 | review_papers | Literature Review |
| 21 | review_sections | Literature Review |
| 22 | review_citations | Literature Review |
| 23 | processing_jobs | Job Orchestration |
| 24 | job_events | Job Orchestration |
| 25 | user_preferences | Usage & Auditing |
| 26 | usage_events | Usage & Auditing |
| 27 | audit_logs | Usage & Auditing |

---

# 19. Future Database Considerations

The initial database design should support future improvements without requiring unnecessary complexity in the first release.

Potential enhancements include:

- Subscription and billing tables.
- Organization-level workspaces.
- Advanced paper-sharing permissions.
- Public research paper catalogue.
- Saved searches and research alerts.
- Conversation attachments.
- Review version history.
- Advanced usage aggregation.
- Database partitioning for high-volume audit and usage events.

These features should be introduced when the product requirements justify them.

---

# 20. Conclusion

The ResearchMate Core Database provides the foundation for application-level operations.

It separates user identity, workspace collaboration, shared paper management, conversations, literature reviews, and job coordination into clearly defined modules.

The design follows three important architectural principles:

1. **Shared research resources:** Papers can be reused across workspaces without duplicating their metadata and files.
2. **Workspace-based collaboration:** Conversations, research activities, and permissions are organized around workspaces.
3. **Service ownership:** Java manages core application data, while Python manages AI and document-processing data.

This structure provides a maintainable starting point for implementing ResearchMate with Spring Boot, PostgreSQL, Flyway, and the Python AI Service.