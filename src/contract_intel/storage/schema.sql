CREATE TABLE IF NOT EXISTS contracts (
    contract_id   TEXT PRIMARY KEY,
    title         TEXT NOT NULL,
    counterparty  TEXT,
    contract_type TEXT NOT NULL,
    source_file   TEXT NOT NULL,
    page_count    INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
    document_id    TEXT PRIMARY KEY,
    contract_id    TEXT NOT NULL REFERENCES contracts(contract_id) ON DELETE CASCADE,
    role           TEXT NOT NULL CHECK (role IN ('base', 'amendment', 'schedule')),
    effective_date TEXT,
    supersedes     TEXT
);

CREATE TABLE IF NOT EXISTS clauses (
    clause_id    TEXT PRIMARY KEY,
    document_id  TEXT NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    contract_id  TEXT NOT NULL REFERENCES contracts(contract_id) ON DELETE CASCADE,
    ordinal      INTEGER NOT NULL,
    number       TEXT,
    heading      TEXT,
    heading_path TEXT NOT NULL,  -- JSON list
    parent_id    TEXT,
    level        INTEGER NOT NULL,
    text         TEXT NOT NULL,
    page_start   INTEGER NOT NULL,
    page_end     INTEGER NOT NULL,
    char_start   INTEGER NOT NULL,
    char_end     INTEGER NOT NULL,
    is_redacted  INTEGER NOT NULL,
    node_type    TEXT NOT NULL DEFAULT 'clause'
);
CREATE INDEX IF NOT EXISTS idx_clauses_contract ON clauses(contract_id, ordinal);

CREATE TABLE IF NOT EXISTS definitions (
    contract_id      TEXT NOT NULL REFERENCES contracts(contract_id) ON DELETE CASCADE,
    term             TEXT NOT NULL,
    definition_text  TEXT NOT NULL,
    source_clause_id TEXT NOT NULL,
    PRIMARY KEY (contract_id, term, source_clause_id)
);

-- Contract register (7 fields per contract). No foreign key to contracts: the register is
-- built from the parsed JSON and may be (re)built independently of the ingestion tables.
CREATE TABLE IF NOT EXISTS contract_register (
    contract_id    TEXT NOT NULL,
    field          TEXT NOT NULL,
    value          TEXT NOT NULL,
    basis          TEXT NOT NULL CHECK (basis IN ('stated', 'derived', 'unknown')),
    clause_id      TEXT NOT NULL,
    quote          TEXT NOT NULL,
    page           INTEGER,
    validation     TEXT NOT NULL DEFAULT '',
    model          TEXT,
    prompt_sha256  TEXT,
    parser_version TEXT,
    extracted_at   TEXT,
    split          TEXT NOT NULL DEFAULT 'dev' CHECK (split IN ('dev', 'holdout')),
    PRIMARY KEY (contract_id, field)
);
