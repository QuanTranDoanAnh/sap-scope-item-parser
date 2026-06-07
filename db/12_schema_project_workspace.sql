CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_code TEXT,
    project_name TEXT NOT NULL,
    customer_name TEXT,
    opportunity_name TEXT,
    country TEXT,
    industry TEXT,
    solution_area TEXT,
    deployment_model TEXT,
    status TEXT DEFAULT 'ACTIVE',
    -- ACTIVE / ON_HOLD / COMPLETED / ARCHIVED
    description TEXT,
    created_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_customer_name ON projects(customer_name);
CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at DESC);
NOTIFY pgrst,
'reload schema';
ALTER TABLE requirement_extraction_sessions
ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES projects(id) ON DELETE
SET NULL;
ALTER TABLE recommendation_sessions
ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES projects(id) ON DELETE
SET NULL;
ALTER TABLE requirement_coverage_snapshots
ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES projects(id) ON DELETE
SET NULL;
ALTER TABLE requirement_fit_gap_snapshots
ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES projects(id) ON DELETE
SET NULL;
ALTER TABLE background_jobs
ADD COLUMN IF NOT EXISTS project_id UUID REFERENCES projects(id) ON DELETE
SET NULL;
CREATE INDEX IF NOT EXISTS idx_requirement_extraction_sessions_project ON requirement_extraction_sessions(project_id);
CREATE INDEX IF NOT EXISTS idx_recommendation_sessions_project ON recommendation_sessions(project_id);
CREATE INDEX IF NOT EXISTS idx_requirement_coverage_snapshots_project ON requirement_coverage_snapshots(project_id);
CREATE INDEX IF NOT EXISTS idx_requirement_fit_gap_snapshots_project ON requirement_fit_gap_snapshots(project_id);
CREATE INDEX IF NOT EXISTS idx_background_jobs_project ON background_jobs(project_id);
NOTIFY pgrst,
'reload schema';