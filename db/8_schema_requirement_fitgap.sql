CREATE TABLE IF NOT EXISTS requirement_fit_gap_snapshots (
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
    coverage_status TEXT,
    fit_gap_status TEXT,
    -- FIT_TO_STANDARD / CONFIGURATION_REQUIRED / INTEGRATION_REQUIRED / EXTENSION_REQUIRED / MANUAL_REVIEW / UNCOVERED
    fit_gap_reason TEXT,
    recommended_action TEXT,
    complexity_signal TEXT,
    risk_level TEXT,
    supporting_scope_items JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_requirement_fit_gap_session ON requirement_fit_gap_snapshots(extraction_session_id);
CREATE INDEX IF NOT EXISTS idx_requirement_fit_gap_requirement ON requirement_fit_gap_snapshots(extracted_requirement_id);
CREATE INDEX IF NOT EXISTS idx_requirement_fit_gap_status ON requirement_fit_gap_snapshots(fit_gap_status);
CREATE INDEX IF NOT EXISTS idx_requirement_fit_gap_risk ON requirement_fit_gap_snapshots(risk_level);
NOTIFY pgrst,
'reload schema';