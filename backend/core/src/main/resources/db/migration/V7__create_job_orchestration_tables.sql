-- Module F: Job Orchestration (2 tables)
-- Tables: processing_jobs, job_events

CREATE TABLE core_schema.processing_jobs (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID         NULL,
    requested_by    UUID         NOT NULL,
    job_type        VARCHAR(50)  NOT NULL,
    resource_type   VARCHAR(50)  NOT NULL,
    resource_id     UUID         NOT NULL,
    ai_job_id       UUID         NULL, -- External Python AI job UUID (no cross-schema FK)
    idempotency_key VARCHAR(255) NOT NULL,
    status          VARCHAR(30)  NOT NULL DEFAULT 'QUEUED',
    progress        INTEGER      NOT NULL DEFAULT 0,
    attempt_count   INTEGER      NOT NULL DEFAULT 0,
    error_code      VARCHAR(100) NULL,
    error_message   TEXT         NULL,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at      TIMESTAMPTZ  NULL,
    completed_at    TIMESTAMPTZ  NULL,
    CONSTRAINT fk_processing_jobs_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE SET NULL,
    CONSTRAINT fk_processing_jobs_requested_by
        FOREIGN KEY (requested_by) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT uq_processing_jobs_user_type_idempotency UNIQUE (requested_by, job_type, idempotency_key),
    CONSTRAINT chk_processing_jobs_job_type CHECK (
        job_type IN ('PDF_INGESTION', 'LITERATURE_REVIEW', 'KNOWLEDGE_GRAPH')
    ),
    CONSTRAINT chk_processing_jobs_status CHECK (
        status IN ('QUEUED', 'PROCESSING', 'RETRYING', 'COMPLETED', 'FAILED', 'CANCEL_REQUESTED', 'CANCELLED')
    ),
    CONSTRAINT chk_processing_jobs_progress_range CHECK (progress BETWEEN 0 AND 100),
    CONSTRAINT chk_processing_jobs_attempt_nonnegative CHECK (attempt_count >= 0)
);

CREATE INDEX idx_processing_jobs_status_created_at
    ON core_schema.processing_jobs (status, created_at);

CREATE INDEX idx_processing_jobs_workspace_created_at
    ON core_schema.processing_jobs (workspace_id, created_at)
    WHERE workspace_id IS NOT NULL;

CREATE INDEX idx_processing_jobs_requested_by
    ON core_schema.processing_jobs (requested_by);

CREATE INDEX idx_processing_jobs_ai_job_id
    ON core_schema.processing_jobs (ai_job_id)
    WHERE ai_job_id IS NOT NULL;

CREATE TABLE core_schema.job_events (
    id                UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id            UUID        NOT NULL,
    external_event_id UUID        NULL, -- Callback idempotency identifier from Python AI
    event_type        VARCHAR(50) NOT NULL,
    message           TEXT        NULL,
    progress          INTEGER     NULL,
    metadata          JSONB       NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_job_events_job
        FOREIGN KEY (job_id) REFERENCES core_schema.processing_jobs (id) ON DELETE CASCADE,
    CONSTRAINT uq_job_events_external_event_id UNIQUE (external_event_id),
    CONSTRAINT chk_job_events_progress_range CHECK (
        progress IS NULL OR (progress BETWEEN 0 AND 100)
    )
);

CREATE INDEX idx_job_events_job_id_created_at
    ON core_schema.job_events (job_id, created_at);
