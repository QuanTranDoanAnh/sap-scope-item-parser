CREATE TABLE IF NOT EXISTS requirement_scope_item_matches (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    extraction_session_id UUID REFERENCES requirement_extraction_sessions(id) ON DELETE CASCADE,
    extracted_requirement_id UUID REFERENCES extracted_requirements(id) ON DELETE CASCADE,
    recommendation_session_id UUID REFERENCES recommendation_sessions(id) ON DELETE
    SET NULL,
        requirement_code TEXT,
        requirement_text TEXT,
        business_area TEXT,
        process_name TEXT,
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
        created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_req_scope_matches_extraction_session ON requirement_scope_item_matches(extraction_session_id);
CREATE INDEX IF NOT EXISTS idx_req_scope_matches_requirement ON requirement_scope_item_matches(extracted_requirement_id);
CREATE INDEX IF NOT EXISTS idx_req_scope_matches_scope_item ON requirement_scope_item_matches(scope_item_code);
CREATE INDEX IF NOT EXISTS idx_req_scope_matches_recommendation_session ON requirement_scope_item_matches(recommendation_session_id);
NOTIFY pgrst,
'reload schema';
ALTER TABLE recommendation_candidates
ADD COLUMN IF NOT EXISTS supporting_segments JSONB DEFAULT '[]'::jsonb;
NOTIFY pgrst,
'reload schema';