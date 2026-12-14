CREATE EXTENSION IF NOT EXISTS vector;

-- What a document is, and who may search it.
CREATE TABLE IF NOT EXISTS documents (
    id                BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    doc_key           TEXT NOT NULL UNIQUE,          -- e.g. 'posh_handbook'
    doc_type          TEXT NOT NULL
                      CHECK (doc_type IN ('law_guidance', 'company_policy', 'agreement')),
    title             TEXT NOT NULL,
    company_id        TEXT,                          -- NULL = applies to everyone
    allowed_roles     TEXT[] NOT NULL,
    owner_employee_id INTEGER                        -- NULL = shared document
);

-- Each edition of a document. Only the 'active' one is searched.
CREATE TABLE IF NOT EXISTS document_versions (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id     BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    version         INTEGER NOT NULL,
    effective_from  DATE NOT NULL,
    status          TEXT NOT NULL DEFAULT 'draft'
                    CHECK (status IN ('draft', 'active', 'retired')),
    file_sha256     TEXT NOT NULL,                   -- hash of the ingested file
    embedding_model TEXT NOT NULL,
    chunking_config TEXT NOT NULL,                   -- re-ingest if this changes
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (document_id, version)
);

CREATE UNIQUE INDEX IF NOT EXISTS one_active_version
    ON document_versions (document_id) WHERE status = 'active';

-- The searchable pieces of one version.
CREATE TABLE IF NOT EXISTS chunks (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    version_id     BIGINT NOT NULL REFERENCES document_versions(id) ON DELETE CASCADE,
    parent_id      BIGINT REFERENCES chunks(id) ON DELETE CASCADE,  -- parent-child (M3)
    section_no     TEXT,                             -- e.g. '4.8'
    heading_path   TEXT NOT NULL,
    printed_page   INTEGER,                          -- for citations
    content        TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    embedding      vector(1536),                     -- NULL for parent chunks
    tsv            tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED
);

CREATE INDEX IF NOT EXISTS chunks_version_id_idx ON chunks (version_id);

-- No HNSW index yet: exact search is the baseline to compare it against.
