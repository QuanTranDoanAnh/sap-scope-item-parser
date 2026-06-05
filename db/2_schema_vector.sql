CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS scope_item_chunks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    document_id UUID REFERENCES documents(id) ON DELETE
    SET NULL,
        scope_item_code TEXT NOT NULL,
        title TEXT,
        country TEXT NOT NULL DEFAULT '',
        release_version TEXT NOT NULL DEFAULT '',
        chunk_type TEXT NOT NULL,
        chunk_text TEXT NOT NULL,
        chunk_index INTEGER DEFAULT 0,
        source_file_name TEXT,
        document_type TEXT,
        metadata JSONB DEFAULT '{}'::jsonb,
        embedding vector(1536),
        created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_scope_item_chunks_scope_item_code ON scope_item_chunks(scope_item_code);
CREATE INDEX IF NOT EXISTS idx_scope_item_chunks_chunk_type ON scope_item_chunks(chunk_type);
CREATE INDEX IF NOT EXISTS idx_scope_item_chunks_embedding ON scope_item_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
CREATE OR REPLACE FUNCTION match_scope_item_chunks (
        query_embedding vector(1536),
        match_count int DEFAULT 20
    ) RETURNS TABLE (
        chunk_id UUID,
        scope_item_id UUID,
        scope_item_code TEXT,
        title TEXT,
        country TEXT,
        release_version TEXT,
        chunk_type TEXT,
        chunk_text TEXT,
        source_file_name TEXT,
        document_type TEXT,
        similarity FLOAT
    ) LANGUAGE plpgsql AS $$ BEGIN -- Improve ivfflat recall. Higher probes = slower but better recall.
    PERFORM set_config('ivfflat.probes', '100', true);
RETURN QUERY
SELECT c.id AS chunk_id,
    c.scope_item_id,
    c.scope_item_code,
    c.title,
    c.country,
    c.release_version,
    c.chunk_type,
    c.chunk_text,
    c.source_file_name,
    c.document_type,
    1 - (c.embedding <=> query_embedding) AS similarity
FROM scope_item_chunks c
WHERE c.embedding IS NOT NULL
ORDER BY c.embedding <=> query_embedding
LIMIT match_count;
END;
$$;