-- Module E: Literature Review Management (4 tables)
-- Tables: literature_reviews, review_papers, review_sections, review_citations

CREATE TABLE core_schema.literature_reviews (
    id                 UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id       UUID         NOT NULL,
    created_by         UUID         NOT NULL,
    title              VARCHAR(255) NOT NULL,
    research_question  TEXT         NOT NULL,
    instructions       TEXT         NULL,
    status             VARCHAR(30)  NOT NULL DEFAULT 'DRAFT',
    output_format      VARCHAR(30)  NOT NULL DEFAULT 'MARKDOWN',
    result_storage_key TEXT         NULL,
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at       TIMESTAMPTZ  NULL,
    CONSTRAINT fk_literature_reviews_workspace
        FOREIGN KEY (workspace_id) REFERENCES core_schema.workspaces (id) ON DELETE CASCADE,
    CONSTRAINT fk_literature_reviews_created_by
        FOREIGN KEY (created_by) REFERENCES core_schema.users (id) ON DELETE RESTRICT,
    CONSTRAINT chk_literature_reviews_title_nonempty CHECK (BTRIM(title) <> ''),
    CONSTRAINT chk_literature_reviews_question_nonempty CHECK (BTRIM(research_question) <> ''),
    CONSTRAINT chk_literature_reviews_status CHECK (
        status IN ('DRAFT', 'QUEUED', 'PROCESSING', 'NEEDS_REVIEW', 'COMPLETED', 'FAILED')
    ),
    CONSTRAINT chk_literature_reviews_output_format CHECK (
        output_format IN ('PDF', 'DOCX', 'MARKDOWN', 'STRUCTURED')
    )
);

CREATE INDEX idx_literature_reviews_workspace_id
    ON core_schema.literature_reviews (workspace_id);

CREATE INDEX idx_literature_reviews_created_by
    ON core_schema.literature_reviews (created_by);

CREATE TRIGGER trg_literature_reviews_updated_at
    BEFORE UPDATE ON core_schema.literature_reviews
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.review_papers (
    id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id     UUID        NOT NULL,
    paper_id      UUID        NOT NULL,
    paper_file_id UUID        NOT NULL,
    added_at      TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_review_papers_review
        FOREIGN KEY (review_id) REFERENCES core_schema.literature_reviews (id) ON DELETE CASCADE,
    CONSTRAINT fk_review_papers_paper
        FOREIGN KEY (paper_id) REFERENCES core_schema.papers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_review_papers_paper_file
        FOREIGN KEY (paper_file_id) REFERENCES core_schema.paper_files (id) ON DELETE RESTRICT,
    CONSTRAINT uq_review_papers_review_paper UNIQUE (review_id, paper_id)
);

CREATE INDEX idx_review_papers_paper_id
    ON core_schema.review_papers (paper_id);

CREATE TABLE core_schema.review_sections (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    review_id         UUID         NOT NULL,
    parent_section_id UUID         NULL,
    title             VARCHAR(255) NOT NULL,
    content           TEXT         NULL,
    section_order     INTEGER      NOT NULL,
    metadata          JSONB        NULL,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_review_sections_review
        FOREIGN KEY (review_id) REFERENCES core_schema.literature_reviews (id) ON DELETE CASCADE,
    CONSTRAINT fk_review_sections_parent
        FOREIGN KEY (parent_section_id) REFERENCES core_schema.review_sections (id) ON DELETE CASCADE,
    CONSTRAINT uq_review_sections_review_order UNIQUE (review_id, section_order),
    CONSTRAINT chk_review_sections_title_nonempty CHECK (BTRIM(title) <> ''),
    CONSTRAINT chk_review_sections_order_positive CHECK (section_order > 0)
);

CREATE TRIGGER trg_review_sections_updated_at
    BEFORE UPDATE ON core_schema.review_sections
    FOR EACH ROW
    EXECUTE FUNCTION core_schema.set_updated_at();

CREATE TABLE core_schema.review_citations (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    review_section_id UUID         NOT NULL,
    paper_id          UUID         NOT NULL,
    paper_file_id     UUID         NOT NULL,
    source_chunk_id   UUID         NOT NULL, -- External AI chunk UUID (no cross-schema FK)
    citation_number   INTEGER      NOT NULL,
    page_number       INTEGER      NULL,
    section_title     VARCHAR(255) NULL,
    evidence_text     TEXT         NOT NULL,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_review_citations_section
        FOREIGN KEY (review_section_id) REFERENCES core_schema.review_sections (id) ON DELETE CASCADE,
    CONSTRAINT fk_review_citations_paper
        FOREIGN KEY (paper_id) REFERENCES core_schema.papers (id) ON DELETE RESTRICT,
    CONSTRAINT fk_review_citations_paper_file
        FOREIGN KEY (paper_file_id) REFERENCES core_schema.paper_files (id) ON DELETE RESTRICT,
    CONSTRAINT uq_review_citations_section_number UNIQUE (review_section_id, citation_number),
    CONSTRAINT chk_review_citations_number_positive CHECK (citation_number > 0),
    CONSTRAINT chk_review_citations_page_positive CHECK (page_number IS NULL OR page_number > 0)
);

CREATE INDEX idx_review_citations_paper_id
    ON core_schema.review_citations (paper_id);

CREATE INDEX idx_review_citations_paper_file_id
    ON core_schema.review_citations (paper_file_id);
