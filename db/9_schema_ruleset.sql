CREATE TABLE IF NOT EXISTS rule_sets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    rule_set_name TEXT NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT false,
    created_by TEXT,
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS coverage_threshold_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    rule_set_id UUID REFERENCES rule_sets(id) ON DELETE CASCADE,
    covered_threshold NUMERIC DEFAULT 0.60,
    partially_covered_threshold NUMERIC DEFAULT 0.45,
    weak_threshold NUMERIC DEFAULT 0.25,
    use_rank_gap BOOLEAN DEFAULT true,
    rank_gap_threshold NUMERIC DEFAULT 0.08,
    evidence_bonus_enabled BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS fit_gap_keyword_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    rule_set_id UUID REFERENCES rule_sets(id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    -- INTEGRATION / EXTENSION / CONFIGURATION / HIGH_RISK
    keyword TEXT NOT NULL,
    weight NUMERIC DEFAULT 1.0,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS effort_profile_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    rule_set_id UUID REFERENCES rule_sets(id) ON DELETE CASCADE,
    complexity_class TEXT NOT NULL,
    -- Simple / Medium / Complex
    effort_explore NUMERIC DEFAULT 0,
    effort_realize NUMERIC DEFAULT 0,
    effort_test NUMERIC DEFAULT 0,
    effort_deploy NUMERIC DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_rule_sets_active ON rule_sets(is_active);
CREATE INDEX IF NOT EXISTS idx_coverage_threshold_rules_rule_set ON coverage_threshold_rules(rule_set_id);
CREATE INDEX IF NOT EXISTS idx_fit_gap_keyword_rules_rule_set ON fit_gap_keyword_rules(rule_set_id);
CREATE INDEX IF NOT EXISTS idx_effort_profile_rules_rule_set ON effort_profile_rules(rule_set_id);
NOTIFY pgrst,
'reload schema';
INSERT INTO rule_sets (
        rule_set_name,
        description,
        is_active,
        created_by
    )
VALUES (
        'Default SAP Public Cloud Presales Rules',
        'Default MVP-13 rule set for SAP Scope Item matching, coverage, fit-gap and effort estimation.',
        true,
        'system'
    ) ON CONFLICT DO NOTHING;
DO $$
DECLARE v_rule_set_id UUID;
BEGIN
SELECT id INTO v_rule_set_id
FROM rule_sets
WHERE rule_set_name = 'Default SAP Public Cloud Presales Rules'
LIMIT 1;
INSERT INTO coverage_threshold_rules (
        rule_set_id,
        covered_threshold,
        partially_covered_threshold,
        weak_threshold,
        use_rank_gap,
        rank_gap_threshold,
        evidence_bonus_enabled
    )
VALUES (
        v_rule_set_id,
        0.60,
        0.45,
        0.25,
        true,
        0.08,
        true
    );
INSERT INTO fit_gap_keyword_rules (rule_set_id, category, keyword, weight)
VALUES (v_rule_set_id, 'INTEGRATION', 'integration', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'interface', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'api', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'idoc', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'edi', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'odata', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'middleware', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'sap btp', 1.0),
    (
        v_rule_set_id,
        'INTEGRATION',
        'cloud integration',
        1.0
    ),
    (
        v_rule_set_id,
        'INTEGRATION',
        'external system',
        1.0
    ),
    (v_rule_set_id, 'INTEGRATION', 'third party', 1.0),
    (v_rule_set_id, 'INTEGRATION', 'bank', 1.0),
    (v_rule_set_id, 'EXTENSION', 'custom', 1.0),
    (v_rule_set_id, 'EXTENSION', 'customization', 1.0),
    (v_rule_set_id, 'EXTENSION', 'enhancement', 1.0),
    (v_rule_set_id, 'EXTENSION', 'extension', 1.0),
    (v_rule_set_id, 'EXTENSION', 'develop', 1.0),
    (v_rule_set_id, 'EXTENSION', 'development', 1.0),
    (v_rule_set_id, 'EXTENSION', 'bespoke', 1.0),
    (v_rule_set_id, 'EXTENSION', 'custom field', 1.0),
    (v_rule_set_id, 'EXTENSION', 'custom report', 1.0),
    (
        v_rule_set_id,
        'EXTENSION',
        'custom workflow',
        1.0
    ),
    (v_rule_set_id, 'CONFIGURATION', 'configure', 1.0),
    (
        v_rule_set_id,
        'CONFIGURATION',
        'configuration',
        1.0
    ),
    (v_rule_set_id, 'CONFIGURATION', 'setting', 1.0),
    (v_rule_set_id, 'CONFIGURATION', 'setup', 1.0),
    (
        v_rule_set_id,
        'CONFIGURATION',
        'determination',
        1.0
    ),
    (v_rule_set_id, 'CONFIGURATION', 'pricing', 1.0),
    (v_rule_set_id, 'CONFIGURATION', 'output', 1.0),
    (v_rule_set_id, 'CONFIGURATION', 'tax', 1.0),
    (v_rule_set_id, 'CONFIGURATION', 'approval', 1.0),
    (
        v_rule_set_id,
        'CONFIGURATION',
        'account determination',
        1.0
    ),
    (v_rule_set_id, 'HIGH_RISK', 'real-time', 1.0),
    (v_rule_set_id, 'HIGH_RISK', 'legacy', 1.0),
    (v_rule_set_id, 'HIGH_RISK', 'migration', 1.0),
    (v_rule_set_id, 'HIGH_RISK', 'multi-country', 1.0),
    (v_rule_set_id, 'HIGH_RISK', 'multi-company', 1.0),
    (v_rule_set_id, 'HIGH_RISK', 'intercompany', 1.0),
    (
        v_rule_set_id,
        'HIGH_RISK',
        'tax localization',
        1.0
    ),
    (v_rule_set_id, 'HIGH_RISK', 'statutory', 1.0),
    (v_rule_set_id, 'HIGH_RISK', 'regulatory', 1.0),
    (
        v_rule_set_id,
        'HIGH_RISK',
        'bank integration',
        1.0
    );
INSERT INTO effort_profile_rules (
        rule_set_id,
        complexity_class,
        effort_explore,
        effort_realize,
        effort_test,
        effort_deploy
    )
VALUES (v_rule_set_id, 'Simple', 1.0, 3.0, 2.0, 1.0),
    (v_rule_set_id, 'Medium', 2.0, 6.0, 4.0, 2.0),
    (v_rule_set_id, 'Complex', 3.0, 10.0, 6.0, 3.0);
END $$;
NOTIFY pgrst,
'reload schema';