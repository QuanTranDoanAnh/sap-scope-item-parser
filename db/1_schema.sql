CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE TABLE IF NOT EXISTS uploaded_packages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    package_name TEXT NOT NULL,
    source_file_name TEXT,
    total_documents INTEGER DEFAULT 0,
    total_scope_items INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS scope_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_code TEXT NOT NULL,
    title TEXT,
    release_version TEXT,
    country TEXT,
    language TEXT,
    purpose TEXT,
    accounting_impact BOOLEAN DEFAULT FALSE,
    confidence TEXT,
    source_package_id UUID REFERENCES uploaded_packages(id) ON DELETE
    SET NULL,
        created_at TIMESTAMPTZ DEFAULT now(),
        updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_scope_item_unique_idx ON scope_items (
    scope_item_code,
    COALESCE(country, ''),
    COALESCE(release_version, '')
);
CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    source_package_id UUID REFERENCES uploaded_packages(id) ON DELETE
    SET NULL,
        file_name TEXT NOT NULL,
        file_path TEXT,
        file_extension TEXT,
        document_type TEXT,
        scope_item_code TEXT,
        release_version TEXT,
        language TEXT,
        country TEXT,
        raw_text TEXT,
        text_length INTEGER DEFAULT 0,
        extraction_status TEXT,
        extraction_error TEXT,
        created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS scope_item_roles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    role_name TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(scope_item_id, role_name)
);
CREATE TABLE IF NOT EXISTS scope_item_master_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    master_data_name TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(scope_item_id, master_data_name)
);
CREATE TABLE IF NOT EXISTS scope_item_process_steps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    step_name TEXT NOT NULL,
    sequence_no INTEGER,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS scope_item_apps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    app_name TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(scope_item_id, app_name)
);
CREATE TABLE IF NOT EXISTS scope_item_setup_activities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    activity_name TEXT NOT NULL,
    sequence_no INTEGER,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS scope_item_dependencies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    dependency_code TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(scope_item_id, dependency_code)
);
CREATE TABLE IF NOT EXISTS scope_item_integration_signals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    signal_name TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(scope_item_id, signal_name)
);
CREATE TABLE IF NOT EXISTS estimation_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    scope_item_id UUID REFERENCES scope_items(id) ON DELETE CASCADE,
    complexity_score NUMERIC,
    complexity_class TEXT,
    effort_low NUMERIC,
    effort_high NUMERIC,
    effort_most_likely NUMERIC,
    explanation JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);