CREATE TABLE IF NOT EXISTS estimation_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id UUID REFERENCES recommendation_sessions(id) ON DELETE CASCADE,
    scope_item_code TEXT NOT NULL,
    title TEXT,
    review_status TEXT,
    workstream TEXT,
    complexity_class TEXT,
    effort_explore NUMERIC DEFAULT 0,
    effort_realize NUMERIC DEFAULT 0,
    effort_test NUMERIC DEFAULT 0,
    effort_deploy NUMERIC DEFAULT 0,
    effort_total NUMERIC DEFAULT 0,
    estimation_basis JSONB DEFAULT '{}'::jsonb,
    assumptions TEXT,
    exclusions TEXT,
    consultant_comment TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_estimation_snapshots_session_id ON estimation_snapshots(session_id);
CREATE INDEX IF NOT EXISTS idx_estimation_snapshots_scope_item_code ON estimation_snapshots(scope_item_code);
NOTIFY pgrst,
'reload schema';