CREATE TABLE IF NOT EXISTS background_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_type TEXT NOT NULL,
    -- REQUIREMENT_EXTRACTION
    -- REQUIREMENT_TO_SCOPE_MATCHING
    -- VECTOR_REBUILD
    -- NEO4J_REBUILD
    -- DDA_REPORT_GENERATION
    status TEXT DEFAULT 'PENDING',
    -- PENDING / RUNNING / COMPLETED / FAILED / CANCELLED
    progress_percent INTEGER DEFAULT 0,
    current_step TEXT,
    input_payload JSONB DEFAULT '{}'::jsonb,
    output_payload JSONB DEFAULT '{}'::jsonb,
    error_message TEXT,
    logs JSONB DEFAULT '[]'::jsonb,
    created_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_background_jobs_status ON background_jobs(status);
CREATE INDEX IF NOT EXISTS idx_background_jobs_type ON background_jobs(job_type);
CREATE INDEX IF NOT EXISTS idx_background_jobs_created_at ON background_jobs(created_at DESC);
NOTIFY pgrst,
'reload schema';