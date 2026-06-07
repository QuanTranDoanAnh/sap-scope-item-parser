CREATE TABLE IF NOT EXISTS requirement_coverage_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    extraction_session_id UUID REFERENCES requirement_extraction_sessions(id) ON DELETE CASCADE,
    extracted_requirement_id UUID REFERENCES extracted_requirements(id) ON DELETE CASCADE,
    requirement_code TEXT,
    business_area TEXT,
    process_name TEXT,
    requirement_text TEXT,
    best_scope_item_code TEXT,
    best_scope_item_title TEXT,
    best_score NUMERIC,
    match_count INTEGER DEFAULT 0,
    coverage_status TEXT,
    -- COVERED / PARTIALLY_COVERED / WEAK / UNCOVERED
    coverage_reason TEXT,
    recommended_action TEXT,
    supporting_scope_items JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_requirement_coverage_session ON requirement_coverage_snapshots(extraction_session_id);
CREATE INDEX IF NOT EXISTS idx_requirement_coverage_requirement ON requirement_coverage_snapshots(extracted_requirement_id);
CREATE INDEX IF NOT EXISTS idx_requirement_coverage_status ON requirement_coverage_snapshots(coverage_status);
NOTIFY pgrst,
'reload schema';