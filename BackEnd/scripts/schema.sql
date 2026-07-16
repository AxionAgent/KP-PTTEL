-- Cara pakai:
--   1. Buka Supabase Dashboard -> project kamu -> SQL Editor -> New query
--   2. Copy-paste seluruh isi file ini -> klik "Run"
--   ATAU jalankan otomatis lewat: python scripts/init_db.py

-- users
--   - role   : teks "Admin" / "Staff" (bukan "admin"/"user")
--   - status : angka 1 = approved/aktif, 0 = pending
--   - phone  : angka (BUKAN teks — nomor yang diawali "0" akan
--              kehilangan "0" di depan; kalau ini masalah, jalankan:
--              ALTER TABLE users ALTER COLUMN phone TYPE TEXT;)
-- Backend (app/utils/user_normalize.py) sudah menyesuaikan otomatis ke
-- konvensi ini. `CREATE TABLE IF NOT EXISTS` di bawah aman dijalankan
-- ulang, tidak menimpa tabel yang sudah ada.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id             BIGSERIAL PRIMARY KEY,
    full_name      TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE,
    employee_id    TEXT,
    department     TEXT,
    phone          BIGINT,
    password_hash  TEXT NOT NULL,
    role           TEXT NOT NULL DEFAULT 'Staff',
    status         SMALLINT NOT NULL DEFAULT 0,
    admin_request_status TEXT DEFAULT NULL, -- NULL | 'pending' | 'approved' | 'declined'
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users (email);
CREATE INDEX IF NOT EXISTS idx_users_status ON users (status);

CREATE TABLE IF NOT EXISTS master_assets (
    id               BIGSERIAL PRIMARY KEY,
    entity_id        TEXT,
    category         TEXT,
    sub_category     TEXT,
    sub_sub          TEXT,
    condition        TEXT,
    last_check_date  DATE,
    year             TEXT,
    dept             TEXT,
    health           TEXT,
    action           TEXT,
    serial_number    TEXT,
    manufacture      TEXT,
    capacity         TEXT,
    speed            TEXT,
    brand            TEXT,
    charger_tab      TEXT,
    casing_tab       TEXT,
    mac              TEXT,
    port             TEXT,
    type             TEXT,
    size             TEXT,
    location         TEXT,
    device_type      TEXT,
    assign_to        TEXT,
    quantity         INTEGER DEFAULT 1,
    notes            TEXT,
    pc_name          TEXT,
    employed_name    TEXT,
    pic              TEXT,
    username         TEXT,
    photo            TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_master_assets_category ON master_assets (category, sub_category);
CREATE INDEX IF NOT EXISTS idx_master_assets_entity_id ON master_assets (entity_id);
CREATE INDEX IF NOT EXISTS idx_master_assets_action ON master_assets (action);
CREATE INDEX IF NOT EXISTS idx_master_assets_condition ON master_assets (condition);

CREATE TABLE IF NOT EXISTS activities (
    id             BIGSERIAL PRIMARY KEY,
    resource       TEXT,
    type           TEXT NOT NULL,
    title          TEXT,
    description    TEXT,
    user_name      TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_activities_created_at ON activities (created_at DESC);


CREATE TABLE IF NOT EXISTS tel_ai_messages (
    id                BIGSERIAL PRIMARY KEY,
    conversation_id    TEXT NOT NULL,
    user_id            BIGINT REFERENCES users(id) ON DELETE SET NULL,
    role               TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content            TEXT NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_tel_ai_conversation ON tel_ai_messages (conversation_id);

-- pgvector + embedding (untuk Tel AI / RAG — lihat README bagian
-- "Tel AI (Groq + RAG)")
CREATE EXTENSION IF NOT EXISTS vector;


ALTER TABLE master_assets ADD COLUMN IF NOT EXISTS embedding vector(384);


ALTER TABLE master_assets ADD COLUMN IF NOT EXISTS photo TEXT;

CREATE INDEX IF NOT EXISTS idx_master_assets_embedding
    ON master_assets USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);


CREATE OR REPLACE FUNCTION match_asset_embeddings(
  query_embedding vector(384),
  match_threshold float,
  match_count int
)
RETURNS TABLE (
  id bigint,
  category text,
  sub_category text,
  description text,
  similarity float
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    master_assets.id,
    master_assets.category,
    master_assets.sub_category,
    concat_ws(
      ' | ',
      master_assets.entity_id,
      master_assets.serial_number,
      master_assets.brand,
      master_assets.condition,
      master_assets.action,
      master_assets.dept,
      master_assets.location,
      master_assets.notes
    ) AS description,
    1 - (master_assets.embedding <=> query_embedding) AS similarity
  FROM master_assets
  WHERE master_assets.embedding IS NOT NULL
    AND 1 - (master_assets.embedding <=> query_embedding) > match_threshold
  ORDER BY similarity DESC
  LIMIT match_count;
END;
$$;

