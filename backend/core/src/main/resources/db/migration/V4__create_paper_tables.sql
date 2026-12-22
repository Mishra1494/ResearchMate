-- Module C: Research Paper Management (6 tables)
-- Tables: papers, paper_authors, paper_files, workspace_papers, tags, paper_tags

CREATE TABLE core_schema.papers (
    id               UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    title            TEXT         NOT NULL,
    abstract         TEXT         NULL,
    doi              VARCHAR(255) NULL,
    publication_year INTEGER      NULL,
    journal          VARCHAR(255) NULL,
    publisher        VARCHAR(255) NULL,
    paper_type       VARCHAR(50)  NULL,
    language         VARCHAR(50)  NULL,
    metadata         JSONB        NULL,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at       TIMESTAMPTZ  NULL,
    CONSTRAINT chk_papers_title_nonempty CHECK (BTRIM(title) <> ''),
    CONSTRAINT chk_papers_publication_year CHECK (
        publication_year IS NULL OR (publication_year BETWEEN 1800 AND 2100)
    )
);

CREATE INDEX idx_papers_title
    ON core_schema.papers
    USING GIN (to_tsvector('english', title));

CREATE INDEX idx_papers_doi
    ON core_schema.papers (doi)
    WHERE doi IS NOT NULL;

CREATE TRIGGER trg_papers_updated_at
    BEFORE UPDATE ON core_schema.papers
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.paper_authors (
    id           UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    paper_id     UUID         NOT NULL,
    author_name  VARCHAR(255) NOT NULL,
    affiliation  VARCHAR(255) NULL,
    orcid        VARCHAR(50)  NULL,
    author_order INTEGER      NOT NULL,
    CONSTRAINT fk_paper_authors_paper
        FOREIGN KEY (paper_id) REFERENCES core_schema.papers (id) ON DELETE CASCADE,
    CONSTRAINT uq_paper_authors_paper_order UNIQUE (paper_id, author_order),
    CONSTRAINT chk_paper_authors_name_nonempty CHECK (BTRIM(author_name) <> ''),
    CONSTRAINT chk_paper_authors_order_positive CHECK (author_order > 0)
);

CREATE TABLE core_schema.paper_files (
    id                 UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    paper_id           UUID         NOT NULL,
    uploaded_by        UUID         NOT NULL,
    storage_provider   VARCHAR(50)  NOT NULL DEFAULT 'SUPABASE',
    storage_bucket     VARCHAR(255) NOT NULL,
    storage_key        TEXT         NOT NULL,
    original_filename  VARCHAR(255) NOT NULL,
    mime_type          VARCHAR(100) NOT NULL,
    file_size_bytes    BIGINT       NOT NULL,
    checksum_sha256    CHAR(64)     NOT NULL,
    version            INTEGER      NOT NULL DEFAULT 1,
    is_active          BOOLEAN      NOT NULL DEFAULT TRUE,
    supersedes_file_id UUID         NULL,
    upload_status      VARCHAR(30)  NOT NULL DEFAULT 'PENDING_UPLOAD',
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_paper_files_paper
        FOREIGN KEY (paper_id) REFERENCES core_schema.papers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_paper_files_uploaded_by
        FOREIGN KEY (uploaded_by) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_paper_files_supersedes
        FOREIGN KEY (supersedes_file_id) REFERENCES core_schema.paper_files (id) ON DELETE SET NULL,
    CONSTRAINT uq_paper_files_storage_key UNIQUE (storage_key),
    CONSTRAINT uq_paper_files_paper_version UNIQUE (paper_id, version),
    CONSTRAINT chk_paper_files_size_positive CHECK (file_size_bytes > 0),
    CONSTRAINT chk_paper_files_version_positive CHECK (version > 0),
    CONSTRAINT chk_paper_files_upload_status CHECK (
        upload_status IN ('PENDING_UPLOAD', 'UPLOADED', 'VERIFIED', 'FAILED', 'DELETED')
    )
);

CREATE INDEX idx_paper_files_paper_id
    ON core_schema.paper_files (paper_id);

CREATE INDEX idx_paper_files_checksum_sha256
    ON core_schema.paper_files (checksum_sha256);

CREATE UNIQUE INDEX uq_paper_files_active_per_paper
    ON core_schema.paper_files (paper_id)
    WHERE is_active = TRUE AND upload_status <> 'DELETED';

CREATE TABLE core_schema.workspace_papers (
    workspace_id UUID        NOT NULL,
    paper_id     UUID        NOT NULL,
    added_by     UUID        NOT NULL,
    added_at     TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status       VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    CONSTRAINT pk_workspace_papers PRIMARY KEY (workspace_id, paper_id),
    CONSTRAINT fk_workspace_papers_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE CASCADE,
    CONSTRAINT fk_workspace_papers_paper
        FOREIGN KEY (paper_id) REFERENCES core_schema.papers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_workspace_papers_added_by
        FOREIGN KEY (added_by) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT chk_workspace_papers_status CHECK (status IN ('ACTIVE', 'ARCHIVED', 'REMOVED'))
);

CREATE INDEX idx_workspace_papers_paper_id
    ON core_schema.workspace_papers (paper_id);

CREATE TABLE core_schema.tags (
    id           UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID         NOT NULL,
    name         VARCHAR(100) NOT NULL,
    color        VARCHAR(20)  NULL,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_tags_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE CASCADE,
    CONSTRAINT uq_tags_workspace_name UNIQUE (workspace_id, name),
    CONSTRAINT uq_tags_workspace_id_id UNIQUE (workspace_id, id),
    CONSTRAINT chk_tags_name_nonempty CHECK (BTRIM(name) <> '')
);

CREATE TABLE core_schema.paper_tags (
    workspace_id UUID        NOT NULL,
    paper_id     UUID        NOT NULL,
    tag_id       UUID        NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_paper_tags PRIMARY KEY (workspace_id, paper_id, tag_id),
    CONSTRAINT fk_paper_tags_workspace_paper
        FOREIGN KEY (workspace_id, paper_id)
        REFERENCES core_schema.workspace_papers (workspace_id, paper_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_paper_tags_workspace_tag
        FOREIGN KEY (workspace_id, tag_id)
        REFERENCES core_schema.tags (workspace_id, id)
        ON DELETE CASCADE
);

CREATE INDEX idx_paper_tags_tag_id
    ON core_schema.paper_tags (tag_id);
