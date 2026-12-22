-- Module G: Usage and Auditing (3 tables)
-- Tables: user_preferences, usage_events, audit_logs

CREATE TABLE core_schema.user_preferences (
    user_id               UUID         PRIMARY KEY,
    theme                 VARCHAR(20)  NOT NULL DEFAULT 'SYSTEM',
    language              VARCHAR(20)  NOT NULL DEFAULT 'en',
    timezone              VARCHAR(100) NULL,
    notification_settings JSONB        NULL,
    preferences           JSONB        NULL,
    updated_at            TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_preferences_user
        FOREIGN KEY (user_id) REFERENCES core_schema.users (id) ON DELETE CASCADE,
    CONSTRAINT chk_user_preferences_theme CHECK (theme IN ('LIGHT', 'DARK', 'SYSTEM'))
);

CREATE TRIGGER trg_user_preferences_updated_at
    BEFORE UPDATE ON core_schema.user_preferences
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.usage_events (
    id            UUID           PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       UUID           NOT NULL,
    workspace_id  UUID           NULL,
    event_type    VARCHAR(100)   NOT NULL,
    resource_type VARCHAR(50)    NULL,
    resource_id   UUID           NULL,
    quantity      NUMERIC(15, 4) NOT NULL DEFAULT 1,
    unit          VARCHAR(30)    NULL,
    metadata      JSONB          NULL,
    created_at    TIMESTAMPTZ    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_usage_events_user
        FOREIGN KEY (user_id) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_usage_events_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE SET NULL,
    CONSTRAINT chk_usage_events_quantity_nonnegative CHECK (quantity >= 0)
);

CREATE INDEX idx_usage_events_user_id_created_at
    ON core_schema.usage_events (user_id, created_at);

CREATE INDEX idx_usage_events_workspace_id_created_at
    ON core_schema.usage_events (workspace_id, created_at)
    WHERE workspace_id IS NOT NULL;

CREATE TABLE core_schema.audit_logs (
    id            UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_user_id UUID         NULL,
    workspace_id  UUID         NULL,
    action        VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50)  NULL,
    resource_id   UUID         NULL,
    ip_address    INET         NULL,
    metadata      JSONB        NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_logs_actor_user
        FOREIGN KEY (actor_user_id) REFERENCES core_schema.users (id) ON DELETE SET NULL,
    CONSTRAINT fk_audit_logs_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE SET NULL
);

CREATE INDEX idx_audit_logs_workspace_id_created_at
    ON core_schema.audit_logs (workspace_id, created_at);

CREATE INDEX idx_audit_logs_actor_user_id_created_at
    ON core_schema.audit_logs (actor_user_id, created_at);

CREATE INDEX idx_audit_logs_resource
    ON core_schema.audit_logs (resource_type, resource_id)
    WHERE resource_id IS NOT NULL;
