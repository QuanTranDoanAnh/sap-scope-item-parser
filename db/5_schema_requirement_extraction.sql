CREATE TABLE IF NOT EXISTS requirement_extraction_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_name TEXT,
    source_file_name TEXT,
    source_type TEXT,
    raw_text TEXT,
    extraction_method TEXT,
    created_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS extracted_requirements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    extraction_session_id UUID REFERENCES requirement_extraction_sessions(id) ON DELETE CASCADE,
    requirement_code TEXT,
    business_area TEXT,
    process_name TEXT,
    requirement_text TEXT NOT NULL,
    keywords TEXT [],
    priority TEXT DEFAULT 'MEDIUM',
    source_excerpt TEXT,
    extraction_method TEXT,
    confidence NUMERIC DEFAULT 0,
    review_status TEXT DEFAULT 'PENDING',
    -- PENDING / CONFIRMED / REJECTED
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_extracted_requirements_session ON extracted_requirements(extraction_session_id);
CREATE INDEX IF NOT EXISTS idx_extracted_requirements_business_area ON extracted_requirements(business_area);
CREATE INDEX IF NOT EXISTS idx_extracted_requirements_review_status ON extracted_requirements(review_status);
NOTIFY pgrst,
'reload schema';