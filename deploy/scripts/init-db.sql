-- =============================================================================
-- LingBo MVP — Database Initialization
-- =============================================================================
-- This file runs only on first container startup.
-- Use for extensions that the app expects (uuid, vector, etc.).
-- =============================================================================

-- UUID generation (used by default IDs)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- pgcrypto for gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Trigram search for fuzzy text matching (e.g. blog titles, prompts)
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- For JSONB GIN indexes (we query inside JSON columns a lot)
-- (built-in, no extension needed, but documented here for reference)

-- Optional: vector search (if you adopt pgvector later for embedding search)
-- CREATE EXTENSION IF NOT EXISTS "vector";

-- Grant privileges (postgres superuser owns extensions automatically)
GRANT ALL PRIVILEGES ON DATABASE lingbo TO lingbo;
