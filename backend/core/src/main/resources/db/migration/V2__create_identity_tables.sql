-- Module A: Identity and Authentication (5 tables)
-- Tables: users, user_identities, refresh_tokens, roles, user_roles

CREATE OR REPLACE FUNCTION core_schema.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;

CREATE TABLE core_schema.users (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    email             VARCHAR(255) NOT NULL,
    full_name         VARCHAR(150) NOT NULL,
    profile_image_url TEXT         NULL,
    email_verified    BOOLEAN      NOT NULL DEFAULT FALSE,
    account_status    VARCHAR(30)  NOT NULL DEFAULT 'ACTIVE',
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at        TIMESTAMPTZ  NULL,
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_email_normalized CHECK (email = LOWER(BTRIM(email)) AND BTRIM(email) <> ''),
    CONSTRAINT chk_users_full_name_nonempty CHECK (BTRIM(full_name) <> ''),
    CONSTRAINT chk_users_account_status CHECK (
        account_status IN ('ACTIVE', 'SUSPENDED', 'PENDING_VERIFICATION', 'DELETED')
    )
);

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON core_schema.users
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.user_identities (
    id               UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          UUID         NOT NULL,
    provider         VARCHAR(30)  NOT NULL,
    provider_subject VARCHAR(255) NOT NULL,
    provider_email   VARCHAR(255) NULL,
    password_hash    TEXT         NULL,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_user_identities_user
        FOREIGN KEY (user_id) REFERENCES core_schema.users (id) ON DELETE CASCADE,
    CONSTRAINT uq_user_identities_provider_subject UNIQUE (provider, provider_subject),
    CONSTRAINT chk_user_identities_provider CHECK (provider IN ('LOCAL', 'GOOGLE')),
    CONSTRAINT chk_user_identities_local_password CHECK (
        provider <> 'LOCAL' OR (password_hash IS NOT NULL AND LENGTH(BTRIM(password_hash)) > 0)
    )
);

CREATE INDEX idx_user_identities_user_id
    ON core_schema.user_identities (user_id);

CREATE TRIGGER trg_user_identities_updated_at
    BEFORE UPDATE ON core_schema.user_identities
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.refresh_tokens (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID        NOT NULL,
    token_hash      TEXT        NOT NULL,
    token_family_id UUID        NOT NULL,
    device_info     JSONB       NULL,
    ip_address      INET        NULL,
    expires_at      TIMESTAMPTZ NOT NULL,
    revoked_at      TIMESTAMPTZ NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_refresh_tokens_user
        FOREIGN KEY (user_id) REFERENCES core_schema.users (id) ON DELETE CASCADE,
    CONSTRAINT uq_refresh_tokens_token_hash UNIQUE (token_hash),
    CONSTRAINT chk_refresh_tokens_expiry CHECK (expires_at > created_at)
);

CREATE INDEX idx_refresh_tokens_user_id
    ON core_schema.refresh_tokens (user_id);

CREATE INDEX idx_refresh_tokens_family_id
    ON core_schema.refresh_tokens (token_family_id);

CREATE INDEX idx_refresh_tokens_active_expiry
    ON core_schema.refresh_tokens (expires_at)
    WHERE revoked_at IS NULL;

CREATE TABLE core_schema.roles (
    id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(50) NOT NULL,
    description TEXT        NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_roles_name UNIQUE (name),
    CONSTRAINT chk_roles_name_nonempty CHECK (BTRIM(name) <> '')
);

INSERT INTO core_schema.roles (name, description)
VALUES
    ('USER', 'Standard ResearchMate user'),
    ('ADMIN', 'Platform administrator')
ON CONFLICT (name) DO NOTHING;

CREATE TABLE core_schema.user_roles (
    user_id     UUID        NOT NULL,
    role_id     UUID        NOT NULL,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_user_roles PRIMARY KEY (user_id, role_id),
    CONSTRAINT fk_user_roles_user
        FOREIGN KEY (user_id) REFERENCES core_schema.users (id) ON DELETE CASCADE,
    CONSTRAINT fk_user_roles_role
        FOREIGN KEY (role_id) REFERENCES core_schema.roles (id) ON DELETE RESTRICT
);

CREATE INDEX idx_user_roles_role_id
    ON core_schema.user_roles (role_id);
