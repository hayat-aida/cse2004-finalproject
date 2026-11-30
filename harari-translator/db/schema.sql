-- Harari translator database schema (PostgreSQL 16 + pgvector + pg_trgm)
-- Loaded automatically by docker-compose on first start.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TYPE review_status AS ENUM ('pending', 'approved', 'rejected');

-- People who contribute or review data
CREATE TABLE contributors (
    id            SERIAL PRIMARY KEY,
    display_name  VARCHAR(120) NOT NULL,
    email         VARCHAR(255) UNIQUE,
    is_reviewer   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Dictionary headwords (Harari side)
CREATE TABLE lexicon_entries (
    id              SERIAL PRIMARY KEY,
    headword        TEXT NOT NULL,              -- Ethiopic (Ge'ez) script
    headword_latin  TEXT,                       -- optional romanization
    part_of_speech  VARCHAR(32),
    notes           TEXT,
    status          review_status NOT NULL DEFAULT 'pending',
    contributor_id  INT REFERENCES contributors(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX lexicon_headword_trgm  ON lexicon_entries USING gin (headword gin_trgm_ops);
CREATE INDEX lexicon_latin_trgm     ON lexicon_entries USING gin (headword_latin gin_trgm_ops);
CREATE INDEX lexicon_status_idx     ON lexicon_entries (status);

-- Meanings of a headword in English / Amharic
CREATE TABLE glosses (
    id                   SERIAL PRIMARY KEY,
    entry_id             INT NOT NULL REFERENCES lexicon_entries(id) ON DELETE CASCADE,
    lang                 VARCHAR(8) NOT NULL,   -- 'en' | 'am'
    text                 TEXT NOT NULL,
    example_har          TEXT,
    example_translation  TEXT
);
CREATE INDEX glosses_entry_idx ON glosses (entry_id);
CREATE INDEX glosses_text_trgm ON glosses USING gin (text gin_trgm_ops);

-- Parallel sentences: every pair has a Harari side + one other language.
-- Embeddings power example retrieval for the LLM prompt.
CREATE TABLE sentence_pairs (
    id               SERIAL PRIMARY KEY,
    har_text         TEXT NOT NULL,
    other_lang       VARCHAR(8) NOT NULL,       -- 'en' | 'am'
    other_text       TEXT NOT NULL,
    source           VARCHAR(64) NOT NULL DEFAULT 'crowd',  -- bible, textbook, crowd, correction...
    status           review_status NOT NULL DEFAULT 'pending',
    contributor_id   INT REFERENCES contributors(id) ON DELETE SET NULL,
    har_embedding    vector(768),
    other_embedding  vector(768),
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at      TIMESTAMPTZ
);
CREATE INDEX pairs_status_lang_idx ON sentence_pairs (status, other_lang);
CREATE INDEX pairs_har_trgm        ON sentence_pairs USING gin (har_text gin_trgm_ops);
CREATE INDEX pairs_other_trgm      ON sentence_pairs USING gin (other_text gin_trgm_ops);
CREATE INDEX pairs_har_vec         ON sentence_pairs USING hnsw (har_embedding vector_cosine_ops);
CREATE INDEX pairs_other_vec       ON sentence_pairs USING hnsw (other_embedding vector_cosine_ops);

-- Every translation served, plus user feedback (used to grow + evaluate the dataset)
CREATE TABLE translation_logs (
    id           SERIAL PRIMARY KEY,
    src_lang     VARCHAR(8) NOT NULL,
    tgt_lang     VARCHAR(8) NOT NULL,
    input_text   TEXT NOT NULL,
    output_text  TEXT NOT NULL,
    engine       VARCHAR(32) NOT NULL,          -- 'memory' | 'llm' | later 'nllb'
    confidence   VARCHAR(8),
    rating       SMALLINT CHECK (rating BETWEEN 1 AND 5),
    correction   TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
