# 07 – Core Database Schema Implementation (Java + Flyway)

**Status:** Completed and verified  
**Date:** 2026-12-22  
**Owner:** Java Core Backend (`backend/core/`)  
**Database & Schema:** Supabase PostgreSQL 17.12 (`core_schema`)  
**Migration Tool:** Flyway (`12.11.0`, `classpath:db/migration`)  
**ORM / Validation:** Spring Data JPA + Hibernate (`ddl-auto: validate`)

---

## 1. Overview & Implemented Tables (27 Application Tables)

Phase 07 implements the full **27-table Core Database Schema** inside `core_schema` via versioned Flyway migrations `V2` through `V8` (building atop Prompt 06's `V1__initial_core_schema.sql`), along with **27 JPA entities**, **3 composite `@Embeddable` IDs**, and **27 Spring Data `JpaRepository` interfaces** validated by Hibernate (`ddl-auto: validate`).

All 27 tables + `flyway_schema_history` (`28` total tables in `core_schema`) are owned by `researchmate_core_migrator`. Zero tables were created in `public`, and `ai_schema` (`alembic_version`) was untouched.

### Module Breakdown

| Module | Migration | Tables | Count |
|---|---|---|---|
| **A. Identity & Authentication** | `V2__create_identity_tables.sql` | `users`, `user_identities`, `refresh_tokens`, `roles`, `user_roles` | 5 |
| **B. Workspaces** | `V3__create_workspace_tables.sql` | `workspaces`, `workspace_members`, `workspace_invitations` | 3 |
| **C. Research Papers (Shared Ownership)** | `V4__create_paper_tables.sql` | `papers`, `paper_authors`, `paper_files`, `workspace_papers`, `tags`, `paper_tags` | 6 |
| **D. Conversations & Chat** | `V5__create_conversation_tables.sql` | `conversations`, `messages`, `message_citations`, `message_feedback` | 4 |
| **E. Literature Reviews** | `V6__create_literature_review_tables.sql` | `literature_reviews`, `review_papers`, `review_sections`, `review_citations` | 4 |
| **F. Job Orchestration** | `V7__create_job_orchestration_tables.sql` | `processing_jobs`, `job_events` | 2 |
| **G. Usage & Auditing** | `V8__create_usage_and_audit_tables.sql` | `user_preferences`, `usage_events`, `audit_logs` | 3 |
| **Total** | **`V2` – `V8`** | | **27** |

---

## 2. Module Purpose & Key Relationships

### Module A — Identity and Authentication (`V2`)
- **`users`**: Canonical user profile (`id`, normalized lowercase `email`, `full_name`, `profile_image_url`, `email_verified`, `account_status`, `created_at`, `updated_at`, `deleted_at`).
- **`user_identities`**: External/local authentication links referencing `users(id)` (`ON DELETE CASCADE`). Supports `LOCAL` (email + required `password_hash`) and `GOOGLE` (`provider_subject` + nullable `password_hash`). Uniquely constrains `(provider, provider_subject)` so an external identity cannot map to two canonical users. OAuth accounts are never auto-linked by email match alone.
- **`refresh_tokens`**: Stores SHA-256 hashed refresh tokens (`token_hash`, `UNIQUE`), `token_family_id` for rotation/reuse detection, `device_info` (`JSONB`), `ip_address` (`INET`), `expires_at`, and `revoked_at`. Raw refresh tokens are never persisted.
- **`roles` & `user_roles`**: RBAC definitions and composite `(user_id, role_id)` join table. `V2` seeds the two minimum system roles: `USER` and `ADMIN`.

### Module B — Workspace Management (`V3`)
- **`workspaces`**: Tenant boundary with `owner_id` (`REFERENCES users(id) ON DELETE RESTRICT`), `visibility` (`PRIVATE` or `PUBLIC`), and `deleted_at`.
- **`workspace_members`**: Per-workspace membership with `role` (`OWNER`, `ADMIN`, `EDITOR`, `VIEWER`) and `UNIQUE (workspace_id, user_id)`.
- **`workspace_invitations`**: Pending/historical workspace invites with hashed token (`invitation_token_hash`, `UNIQUE`), normalized `invited_email`, `role` (`ADMIN`, `EDITOR`, `VIEWER`), `status`, and `expires_at > created_at`.

### Module C — Shared Research Paper Management (`V4`)
- **`papers`**: Global deduplicated paper record (`title`, `abstract`, nullable `doi`, `publication_year`, `journal`, `publisher`, `paper_type`, `language`, `metadata` `JSONB`, `deleted_at`). Does not assume every paper has a DOI.
- **`paper_authors`**: Ordered authors per paper with `UNIQUE (paper_id, author_order)` and optional `affiliation` / `orcid`.
- **`paper_files`**: Tracks PDF object metadata stored in private Supabase Storage (`storage_provider`, `storage_bucket`, `storage_key`, `original_filename`, `mime_type`, `file_size_bytes`, `checksum_sha256` `CHAR(64)`, `version`, `is_active`, `supersedes_file_id`, `upload_status`). Never stores PDF bytes in PostgreSQL. Uses partial unique index `uq_paper_files_active_per_paper` so at most one non-deleted version is `is_active = TRUE` per paper.
- **`workspace_papers`**: Many-to-many association (`PRIMARY KEY (workspace_id, paper_id)`) linking shared `papers` into workspaces (`status`: `ACTIVE`, `ARCHIVED`, `REMOVED`). Uses `ON DELETE RESTRICT` toward `papers` so detaching/deleting a workspace never deletes a paper referenced elsewhere.
- **`tags` & `paper_tags`**: Workspace-scoped tags. `tags` defines `UNIQUE (workspace_id, id)` so `paper_tags` enforces composite foreign keys to both `workspace_papers(workspace_id, paper_id)` and `tags(workspace_id, id)`, preventing cross-workspace tag leakage at the database level.

### Module D — Workspace-Level Conversations & Citations (`V5`)
- **`conversations`**: Belongs strictly to one workspace (`workspace_id` `NOT NULL`, `ON DELETE CASCADE`) and tracks `created_by` (`ON DELETE RESTRICT`) and `status` (`ACTIVE`, `ARCHIVED`).
- **`messages`**: Ordered within a conversation via `UNIQUE (conversation_id, sequence_number)`, with `role` (`USER`, `ASSISTANT`, `SYSTEM`), `status` (`PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`), `parent_message_id` self-reference, `token_usage` (`JSONB`), and `metadata` (`JSONB`).
- **`message_citations`**: Separates evidence traceability from prose (`paper_id`, `paper_file_id`, `source_chunk_id`, `citation_number`, `page_number`, `section_title`, `evidence_text`). `source_chunk_id` is stored as a bare `UUID` referencing Python's `ai_schema` without a cross-schema foreign key.
- **`message_feedback`**: Per-user feedback (`POSITIVE`, `NEGATIVE`) with `UNIQUE (message_id, user_id)`.

### Module E — Literature Reviews (`V6`)
- **`literature_reviews`**: Workspace-scoped synthesis workflow (`research_question`, `instructions`, `status` `DRAFT|QUEUED|PROCESSING|NEEDS_REVIEW|COMPLETED|FAILED`, `output_format` `PDF|DOCX|MARKDOWN|STRUCTURED`, `result_storage_key`). Note: research gap detection produces evidence-backed candidates (`NEEDS_REVIEW`), never automatic novelty claims.
- **`review_papers`**: Links a review to specific `paper_id` + `paper_file_id` (`ON DELETE RESTRICT`) with `UNIQUE (review_id, paper_id)`.
- **`review_sections`**: Hierarchical (`parent_section_id`) and ordered (`UNIQUE (review_id, section_order)`) sections with `metadata` `JSONB`.
- **`review_citations`**: Evidence citations tied to `review_section_id`, `paper_id`, `paper_file_id`, and external AI `source_chunk_id` (`UUID`, no cross-schema FK).

### Module F — Asynchronous Job Orchestration (`V7`)
- **`processing_jobs`**: Tracks Core-to-AI background tasks (`job_type`: `PDF_INGESTION`, `LITERATURE_REVIEW`, `KNOWLEDGE_GRAPH`; `status`: `QUEUED`, `PROCESSING`, `RETRYING`, `COMPLETED`, `FAILED`, `CANCEL_REQUESTED`, `CANCELLED`), `progress` (`0..100`), `attempt_count`, external `ai_job_id` (`UUID`, no cross-schema FK), and `UNIQUE (requested_by, job_type, idempotency_key)`.
- **`job_events`**: Append-only job event stream with `ON DELETE CASCADE` to `processing_jobs(id)` and nullable `UNIQUE (external_event_id)` for idempotent Python AI callbacks.

### Module G — Preferences, Usage & Auditing (`V8`)
- **`user_preferences`**: 1:1 user settings (`user_id` PK & FK `ON DELETE CASCADE`, `theme`, `language`, `timezone`, `notification_settings` `JSONB`, `preferences` `JSONB`).
- **`usage_events`**: Quantitative platform usage telemetry (`quantity NUMERIC(15,4) >= 0`, `unit`, `metadata JSONB`).
- **`audit_logs`**: Immutable action trail (`actor_user_id`, `workspace_id`, `action`, `resource_type`, `resource_id`, `ip_address` `INET`, `metadata JSONB`). Sensitive secrets, raw tokens, and passwords must never be written to `metadata`.

---

## 3. Database Design & Constraints Summary

PostgreSQL metadata inspection in `core_schema` confirms:
- **Primary keys:** `28` (`27` application tables + `flyway_schema_history`), using `UUID DEFAULT gen_random_uuid()` via PostgreSQL 17 core function (except composite-key join tables `user_roles`, `workspace_papers`, `paper_tags`, and 1:1 `user_preferences`).
- **Foreign keys:** `47` explicit constraints (`ON DELETE RESTRICT` on shared `papers`/`paper_files` and creator audit references; `ON DELETE CASCADE` on owned child records; `ON DELETE SET NULL` on optional references like `supersedes_file_id`, `parent_message_id`, `actor_user_id`).
- **Unique constraints:** `19` explicit table constraints (plus partial unique index `uq_paper_files_active_per_paper`).
- **Check constraints:** `45` domain, non-empty string, email normalization (`LOWER(BTRIM(...))`), range (`progress BETWEEN 0 AND 100`, `publication_year BETWEEN 1800 AND 2100`, positive sizes/orders/pages), expiry (`expires_at > created_at`), and `LOCAL` password-hash invariants.
- **Indexes:** `84` indexes across the 27 application tables, including:
  - GIN full-text search index `idx_papers_title` on `to_tsvector('english', title)`
  - Partial indexes on `papers(doi)` (`WHERE doi IS NOT NULL`), `refresh_tokens(expires_at)` (`WHERE revoked_at IS NULL`), `messages(parent_message_id)` (`WHERE parent_message_id IS NOT NULL`), `processing_jobs(workspace_id, created_at)` (`WHERE workspace_id IS NOT NULL`), `processing_jobs(ai_job_id)` (`WHERE ai_job_id IS NOT NULL`), and `audit_logs(resource_type, resource_id)` (`WHERE resource_id IS NOT NULL`)
  - Partial unique index `uq_paper_files_active_per_paper` on `paper_files(paper_id) WHERE is_active = TRUE AND upload_status <> 'DELETED'`
- **`updated_at` Strategy:** Shared PL/pgSQL trigger function `core_schema.set_updated_at()` attached via `BEFORE UPDATE` triggers (`trg_*_updated_at`) on all 8 mutable timestamped tables (`users`, `user_identities`, `workspaces`, `papers`, `conversations`, `literature_reviews`, `review_sections`, `user_preferences`).

---

## 4. Flyway Migration History

Verified live via both `core_schema.flyway_schema_history` and `GET /actuator/flyway`:

| Version | Script | Description | Installed By | Status |
|---|---|---|---|---|
| `1` | `V1__initial_core_schema.sql` | initial core schema | `researchmate_core_migrator` | `SUCCESS` |
| `2` | `V2__create_identity_tables.sql` | create identity tables | `researchmate_core_migrator` | `SUCCESS` |
| `3` | `V3__create_workspace_tables.sql` | create workspace tables | `researchmate_core_migrator` | `SUCCESS` |
| `4` | `V4__create_paper_tables.sql` | create paper tables | `researchmate_core_migrator` | `SUCCESS` |
| `5` | `V5__create_conversation_tables.sql` | create conversation tables | `researchmate_core_migrator` | `SUCCESS` |
| `6` | `V6__create_literature_review_tables.sql` | create literature review tables | `researchmate_core_migrator` | `SUCCESS` |
| `7` | `V7__create_job_orchestration_tables.sql` | create job orchestration tables | `researchmate_core_migrator` | `SUCCESS` |
| `8` | `V8__create_usage_and_audit_tables.sql` | create usage and audit tables | `researchmate_core_migrator` | `SUCCESS` |

---

## 5. Java Persistence Layer (`com.researchmate`)

Added `spring-boot-starter-data-jpa` (`pom.xml`) and configured `spring.jpa` in `application.yml` (`open-in-view: false`, `hibernate.ddl-auto: validate`, `hibernate.default_schema: core_schema`, `hibernate.jdbc.time_zone: UTC`).

Implemented across 8 domain packages (`66` main Java source files):
- `identity/`: `UserEntity`, `UserIdentityEntity`, `RefreshTokenEntity`, `RoleEntity`, `UserRoleId`, `UserRoleEntity` + 5 repositories
- `workspace/`: `WorkspaceEntity`, `WorkspaceMemberEntity`, `WorkspaceInvitationEntity` + 3 repositories
- `paper/`: `PaperEntity`, `PaperAuthorEntity`, `PaperFileEntity`, `WorkspacePaperId`, `WorkspacePaperEntity`, `TagEntity`, `PaperTagId`, `PaperTagEntity` + 6 repositories
- `conversation/`: `ConversationEntity`, `MessageEntity`, `MessageCitationEntity`, `MessageFeedbackEntity` + 4 repositories
- `literature/`: `LiteratureReviewEntity`, `ReviewPaperEntity`, `ReviewSectionEntity`, `ReviewCitationEntity` + 4 repositories
- `job/`: `ProcessingJobEntity`, `JobEventEntity` + 2 repositories
- `usage/`: `UserPreferenceEntity`, `UsageEventEntity` + 2 repositories
- `audit/`: `AuditLogEntity` + `AuditLogRepository`

PostgreSQL-specific type mappings verified under Hibernate `7.4.15.Final`:
- `CHAR(64)` (`checksum_sha256` on `PaperFileEntity`) -> `@JdbcTypeCode(SqlTypes.CHAR)`
- `JSONB` -> `@JdbcTypeCode(SqlTypes.JSON)`
- `INET` (`ip_address` on `RefreshTokenEntity` and `AuditLogEntity`) -> `@JdbcTypeCode(SqlTypes.INET)`

Entities are strictly persistence-layer objects; no controllers or business services expose JPA entities in this phase.

---

## 6. Runtime Permissions & Cross-Schema Isolation

Verified with actual PostgreSQL role credentials:
- **`researchmate_core_migrator`**: Owns all 28 tables in `core_schema`; denied `SELECT` / `CREATE` in `ai_schema`.
- **`researchmate_core_user`**: Permitted `SELECT`/`INSERT`/`UPDATE`/`DELETE` DML on all 27 Core tables (automatically inherited via Phase 06 `ALTER DEFAULT PRIVILEGES`); denied `CREATE TABLE` / `ALTER TABLE` in `core_schema`, `CREATE TABLE` in `public`, and `SELECT` / `CREATE` in `ai_schema`.
- **`researchmate_ai_user` & `researchmate_ai_migrator`**: Denied `SELECT` and `CREATE TABLE` on `core_schema` tables (`users`, `papers`, `flyway_schema_history`).

---

## 7. Business Rules: Database vs. Service-Layer Enforcement

### Enforced at the Database Level (Tested via `researchmate_core_user` SQL probes)
1. Duplicate workspace membership rejected (`uq_workspace_members_workspace_user`).
2. Duplicate workspace-paper link rejected (`pk_workspace_papers`).
3. Shared paper preservation when one workspace link is deleted (`ON DELETE RESTRICT` to `papers`, multi-workspace `workspace_papers` verified).
4. Workspace-scoped tag isolation (`fk_paper_tags_workspace_tag` rejects cross-workspace tagging).
5. Single external identity mapping (`uq_user_identities_provider_subject`) and `LOCAL` password requirement (`chk_user_identities_local_password`).
6. Normalized lowercase non-empty user/invitation emails (`chk_users_email_normalized`, `chk_workspace_invitations_email_normalized`).
7. Lifecycle enum checks (`account_status`, `visibility`, `workspace_members.role`, `workspace_invitations.status`, `paper_files.upload_status`, `conversations.status`, `messages.role/status`, `literature_reviews.status/output_format`, `processing_jobs.job_type/status`).
8. At most one active non-deleted PDF version per paper (`uq_paper_files_active_per_paper`).
9. Message sequence uniqueness (`uq_messages_conversation_sequence`) and required parent conversation FK.
10. Automatic `updated_at` maintenance via `core_schema.set_updated_at()` triggers.

### Requires Service-Layer Enforcement in Future Phases
1. **Workspace `OWNER` consistency & last-owner protection:** Ensuring every workspace has a matching `OWNER` row in `workspace_members` and preventing removal/demotion of the sole remaining `OWNER`.
2. **File version deactivation & Storage sync:** Deactivating the prior `is_active = TRUE` row in `paper_files` inside a transaction before activating a new version, and coordinating physical object cleanup in Supabase Storage.
3. **Authorization & private paper access control:** Verifying workspace membership (`OWNER`/`ADMIN`/`EDITOR`/`VIEWER`) and preventing unauthenticated or cross-tenant access even though `papers` records are shared globally.
4. **Refresh token rotation & family revocation:** Detecting reused rotated tokens and revoking all active tokens sharing `token_family_id`.
5. **Orphaned paper garbage collection:** Optionally cleaning up global `papers` rows that are no longer referenced by any `workspace_papers`, `review_papers`, or citations.
6. **Workspace deletion / ownership transfer:** Handling `ON DELETE RESTRICT` references (`created_by`, `added_by`, `requested_by`, `workspaces.owner_id`) cleanly during account deactivation or deletion.
7. **Sequential message numbering & soft-delete filtering:** Generating monotonic `sequence_number` values safely under concurrency and excluding `deleted_at IS NOT NULL` / `REMOVED` rows in queries.
8. **Cross-service chunk/job reference validation:** Verifying `source_chunk_id` and `ai_job_id` against Python AI internal API responses before persisting citations or job events.
