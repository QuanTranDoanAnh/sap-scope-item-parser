CREATE TABLE IF NOT EXISTS recommendation_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_name TEXT,
    requirement_text TEXT NOT NULL,
    semantic_match_count INTEGER DEFAULT 30,
    top_scope_items INTEGER DEFAULT 10,
    status TEXT DEFAULT 'DRAFT',
    created_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS recommendation_candidates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES recommendation_sessions(id) ON DELETE CASCADE,
    scope_item_code TEXT NOT NULL,
    title TEXT,
    country TEXT,
    release_version TEXT,
    final_score NUMERIC,
    semantic_score NUMERIC,
    lexical_score NUMERIC,
    graph_score NUMERIC,
    rule_boost NUMERIC,
    recall_source TEXT,
    matched_intents TEXT,
    best_chunk_type TEXT,
    source_file TEXT,
    document_type TEXT,
    best_evidence TEXT,
    graph_context JSONB DEFAULT '{}'::jsonb,
    related_scope_items JSONB DEFAULT '[]'::jsonb,
    review_status TEXT DEFAULT 'PENDING',
    -- PENDING / ACCEPTED / REJECTED / OPTIONAL
    consultant_comment TEXT,
    assumptions TEXT,
    exclusions TEXT,
    complexity_override TEXT,
    effort_low_override NUMERIC,
    effort_high_override NUMERIC,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_recommendation_candidates_session_id ON recommendation_candidates(session_id);
CREATE INDEX IF NOT EXISTS idx_recommendation_candidates_scope_item_code ON recommendation_candidates(scope_item_code);
CREATE INDEX IF NOT EXISTS idx_recommendation_candidates_review_status ON recommendation_candidates(review_status);
NOTIFY pgrst,
'reload schema';
ALTER TABLE recommendation_candidates
ADD COLUMN IF NOT EXISTS supporting_segments JSONB DEFAULT '[]'::jsonb;
NOTIFY pgrst,
'reload schema';