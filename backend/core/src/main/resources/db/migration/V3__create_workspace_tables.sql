-- Module B: Workspace Management (3 tables)
-- Tables: workspaces, workspace_members, workspace_invitations

CREATE TABLE core_schema.workspaces (
    id          UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(150) NOT NULL,
    description TEXT         NULL,
    owner_id    UUID         NOT NULL,
    visibility  VARCHAR(20)  NOT NULL DEFAULT 'PRIVATE',
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at  TIMESTAMPTZ  NULL,
    CONSTRAINT fk_workspaces_owner
        FOREIGN KEY (owner_id) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT chk_workspaces_name_nonempty CHECK (BTRIM(name) <> ''),
    CONSTRAINT chk_workspaces_visibility CHECK (visibility IN ('PRIVATE', 'PUBLIC'))
);

CREATE INDEX idx_workspaces_owner_id
    ON core_schema.workspaces (owner_id);

CREATE TRIGGER trg_workspaces_updated_at
    BEFORE UPDATE ON core_schema.workspaces
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.workspace_members (
    id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID        NOT NULL,
    user_id      UUID        NOT NULL,
    role         VARCHAR(30) NOT NULL,
    joined_at    TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_workspace_members_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE CASCADE,
    CONSTRAINT fk_workspace_members_user
        FOREIGN KEY (user_id) REFERENCES core_schema.users (id) ON DELETE CASCADE,
    CONSTRAINT uq_workspace_members_workspace_user UNIQUE (workspace_id, user_id),
    CONSTRAINT chk_workspace_members_role CHECK (role IN ('OWNER', 'ADMIN', 'EDITOR', 'VIEWER'))
);

CREATE INDEX idx_workspace_members_user_id
    ON core_schema.workspace_members (user_id);

CREATE TABLE core_schema.workspace_invitations (
    id                    UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id          UUID         NOT NULL,
    invited_by            UUID         NOT NULL,
    invited_email         VARCHAR(255) NOT NULL,
    role                  VARCHAR(30)  NOT NULL,
    invitation_token_hash TEXT         NOT NULL,
    status                VARCHAR(30)  NOT NULL DEFAULT 'PENDING',
    expires_at            TIMESTAMPTZ  NOT NULL,
    accepted_at           TIMESTAMPTZ  NULL,
    created_at            TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_workspace_invitations_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE CASCADE,
    CONSTRAINT fk_workspace_invitations_invited_by
        FOREIGN KEY (invited_by) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT uq_workspace_invitations_token_hash UNIQUE (invitation_token_hash),
    CONSTRAINT chk_workspace_invitations_email_normalized CHECK (
        invited_email = LOWER(BTRIM(invited_email)) AND BTRIM(invited_email) <> ''
    ),
    CONSTRAINT chk_workspace_invitations_role CHECK (role IN ('ADMIN', 'EDITOR', 'VIEWER')),
    CONSTRAINT chk_workspace_invitations_status CHECK (
        status IN ('PENDING', 'ACCEPTED', 'REJECTED', 'EXPIRED', 'REVOKED')
    ),
    CONSTRAINT chk_workspace_invitations_expiry CHECK (expires_at > created_at)
);

CREATE INDEX idx_workspace_invitations_workspace_id
    ON core_schema.workspace_invitations (workspace_id);

CREATE INDEX idx_workspace_invitations_email
    ON core_schema.workspace_invitations (invited_email);
