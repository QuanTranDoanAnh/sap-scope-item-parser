CREATE TABLE IF NOT EXISTS app_users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE,
    display_name TEXT,
    password_hash TEXT NOT NULL,
    global_role TEXT DEFAULT 'VIEWER',
    -- ADMIN / MANAGER / CONSULTANT / VIEWER
    status TEXT DEFAULT 'ACTIVE',
    -- ACTIVE / DISABLED
    must_change_password BOOLEAN DEFAULT false,
    last_login_at TIMESTAMPTZ,
    created_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS project_members (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    username TEXT NOT NULL REFERENCES app_users(username) ON DELETE CASCADE,
    project_role TEXT DEFAULT 'PROJECT_VIEWER',
    -- PROJECT_OWNER / PROJECT_MANAGER / PROJECT_CONSULTANT / PROJECT_VIEWER
    created_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(project_id, username)
);
CREATE INDEX IF NOT EXISTS idx_app_users_username ON app_users(username);
CREATE INDEX IF NOT EXISTS idx_app_users_email ON app_users(email);
CREATE INDEX IF NOT EXISTS idx_app_users_global_role ON app_users(global_role);
CREATE INDEX IF NOT EXISTS idx_project_members_project ON project_members(project_id);
CREATE INDEX IF NOT EXISTS idx_project_members_username ON project_members(username);
NOTIFY pgrst,
'reload schema';