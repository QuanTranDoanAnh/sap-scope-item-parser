CREATE TABLE IF NOT EXISTS report_templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    template_name TEXT NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT false,
    company_name TEXT,
    report_title TEXT,
    report_subtitle TEXT,
    primary_color_hex TEXT DEFAULT '#1F4E79',
    footer_text TEXT,
    disclaimer_text TEXT,
    created_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS report_template_sections (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    template_id UUID REFERENCES report_templates(id) ON DELETE CASCADE,
    section_key TEXT NOT NULL,
    section_title TEXT NOT NULL,
    section_order INTEGER DEFAULT 0,
    is_enabled BOOLEAN DEFAULT true,
    intro_text TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_report_templates_active ON report_templates(is_active);
CREATE INDEX IF NOT EXISTS idx_report_template_sections_template ON report_template_sections(template_id);
NOTIFY pgrst,
'reload schema';
INSERT INTO report_templates (
        template_name,
        description,
        is_active,
        company_name,
        report_title,
        report_subtitle,
        primary_color_hex,
        footer_text,
        disclaimer_text,
        created_by
    )
VALUES (
        'Default SAP Scope Assessment Template',
        'Default DOCX template for SAP Scope Item Parser DDA-style reports.',
        true,
        'Your Company',
        'SAP Scope and Fit-Gap Assessment Report',
        'Generated from SAP Scope Item Parser / Presales Scoping Assistant',
        '#1F4E79',
        'Confidential - For assessment and proposal preparation only',
        'This report is generated based on extracted customer requirements, SAP Best Practice Scope Item matching results, consultant review inputs, and configurable estimation rules. All recommendations should be validated by qualified SAP consultants before final proposal submission.',
        'system'
    );
DO $$
DECLARE v_template_id UUID;
BEGIN
SELECT id INTO v_template_id
FROM report_templates
WHERE template_name = 'Default SAP Scope Assessment Template'
LIMIT 1;
INSERT INTO report_template_sections (
        template_id,
        section_key,
        section_title,
        section_order,
        is_enabled,
        intro_text
    )
VALUES (
        v_template_id,
        'EXECUTIVE_SUMMARY',
        'Executive Summary',
        1,
        true,
        'This section summarizes the overall requirement coverage, fit-gap result, estimated effort, and key risk indicators.'
    ),
    (
        v_template_id,
        'COVERAGE_ANALYSIS',
        'Requirement Coverage Analysis',
        2,
        true,
        'This section presents how extracted customer requirements are covered by SAP standard Scope Items.'
    ),
    (
        v_template_id,
        'FIT_GAP',
        'Fit-to-Standard / Fit-Gap Assessment',
        3,
        true,
        'This section classifies requirements into fit-to-standard, configuration, integration, extension, manual review, or uncovered categories.'
    ),
    (
        v_template_id,
        'RECOMMENDED_SCOPE',
        'Recommended Scope Items',
        4,
        true,
        'This section lists reviewed SAP Scope Items recommended for inclusion in the project scope.'
    ),
    (
        v_template_id,
        'EFFORT_ESTIMATION',
        'Effort Estimation',
        5,
        true,
        'This section summarizes estimated implementation effort by phase, workstream, and Scope Item.'
    ),
    (
        v_template_id,
        'ASSUMPTIONS_EXCLUSIONS',
        'Assumptions, Exclusions, and Consultant Notes',
        6,
        true,
        'This section captures key assumptions, exclusions, and consultant comments recorded during review.'
    ),
    (
        v_template_id,
        'APPENDIX',
        'Appendix',
        7,
        true,
        'This appendix describes the automated assessment basis and validation reminder.'
    );
END $$;
NOTIFY pgrst,
'reload schema';