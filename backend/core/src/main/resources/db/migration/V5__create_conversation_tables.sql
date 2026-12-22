-- Module D: Conversations and Chat (4 tables)
-- Tables: conversations, messages, message_citations, message_feedback

CREATE TABLE core_schema.conversations (
    id           UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID         NOT NULL,
    created_by   UUID         NOT NULL,
    title        VARCHAR(255) NULL,
    status       VARCHAR(30)  NOT NULL DEFAULT 'ACTIVE',
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    archived_at  TIMESTAMPTZ  NULL,
    CONSTRAINT fk_conversations_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE CASCADE,
    CONSTRAINT fk_conversations_created_by
        FOREIGN KEY (created_by) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT chk_conversations_status CHECK (status IN ('ACTIVE', 'ARCHIVED'))
);

CREATE INDEX idx_conversations_workspace_id
    ON core_schema.conversations (workspace_id);

CREATE INDEX idx_conversations_created_by
    ON core_schema.conversations (created_by);

CREATE TRIGGER trg_conversations_updated_at
    BEFORE UPDATE ON core_schema.conversations
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.messages (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id   UUID         NOT NULL,
    parent_message_id UUID         NULL,
    sender_id         UUID         NULL,
    role              VARCHAR(30)  NOT NULL,
    content           TEXT         NOT NULL,
    content_type      VARCHAR(30)  NOT NULL DEFAULT 'MARKDOWN',
    sequence_number   INTEGER      NOT NULL,
    status            VARCHAR(30)  NOT NULL DEFAULT 'COMPLETED',
    model_provider    VARCHAR(100) NULL,
    model_name        VARCHAR(150) NULL,
    token_usage       JSONB        NULL,
    metadata          JSONB        NULL,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at      TIMESTAMPTZ  NULL,
    CONSTRAINT fk_messages_conversation
        FOREIGN KEY (conversation_id) REFERENCES core_schema.conversations (id) ON DELETE CASCADE,
    CONSTRAINT fk_messages_parent
        FOREIGN KEY (parent_message_id) REFERENCES core_schema.messages (id) ON DELETE SET NULL,
    CONSTRAINT fk_messages_sender
        FOREIGN KEY (sender_id) REFERENCES core_schema.users (id) ON DELETE SET NULL,
    CONSTRAINT uq_messages_conversation_sequence UNIQUE (conversation_id, sequence_number),
    CONSTRAINT chk_messages_role CHECK (role IN ('USER', 'ASSISTANT', 'SYSTEM')),
    CONSTRAINT chk_messages_status CHECK (status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')),
    CONSTRAINT chk_messages_sequence_positive CHECK (sequence_number > 0)
);

CREATE INDEX idx_messages_created_at
    ON core_schema.messages (created_at);

CREATE INDEX idx_messages_parent_message_id
    ON core_schema.messages (parent_message_id)
    WHERE parent_message_id IS NOT NULL;

CREATE TABLE core_schema.message_citations (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id      UUID         NOT NULL,
    paper_id        UUID         NOT NULL,
    paper_file_id   UUID         NOT NULL,
    source_chunk_id UUID         NOT NULL, -- External AI chunk UUID (no cross-schema FK)
    citation_number INTEGER      NOT NULL,
    page_number     INTEGER      NULL,
    section_title   VARCHAR(255) NULL,
    evidence_text   TEXT         NOT NULL,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_message_citations_message
        FOREIGN KEY (message_id) REFERENCES core_schema.messages (id) ON DELETE CASCADE,
    CONSTRAINT fk_message_citations_paper
        FOREIGN KEY (paper_id) REFERENCES core_schema.papers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_message_citations_paper_file
        FOREIGN KEY (paper_file_id) REFERENCES core_schema.paper_files (id) ON DELETE RESTRICT,
    CONSTRAINT uq_message_citations_message_number UNIQUE (message_id, citation_number),
    CONSTRAINT chk_message_citations_number_positive CHECK (citation_number > 0),
    CONSTRAINT chk_message_citations_page_positive CHECK (page_number IS NULL OR page_number > 0)
);

CREATE INDEX idx_message_citations_paper_id
    ON core_schema.message_citations (paper_id);

CREATE INDEX idx_message_citations_paper_file_id
    ON core_schema.message_citations (paper_file_id);

CREATE TABLE core_schema.message_feedback (
    id         UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID        NOT NULL,
    user_id    UUID        NOT NULL,
    rating     VARCHAR(20) NOT NULL,
    comment    TEXT        NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_message_feedback_message
        FOREIGN KEY (message_id) REFERENCES core_schema.messages (id) ON DELETE CASCADE,
    CONSTRAINT fk_message_feedback_user
        FOREIGN KEY (user_id) REFERENCES core_schema.users (id) ON DELETE CASCADE,
    CONSTRAINT uq_message_feedback_message_user UNIQUE (message_id, user_id),
    CONSTRAINT chk_message_feedback_rating CHECK (rating IN ('POSITIVE', 'NEGATIVE'))
);

CREATE INDEX idx_message_feedback_user_id
    ON core_schema.message_feedback (user_id);
