from graph.neo4j_client import get_neo4j_driver
from core.config import config


GRAPH_SCHEMA_STATEMENTS = [
    """
    CREATE CONSTRAINT scope_item_key IF NOT EXISTS
    FOR (s:ScopeItem)
    REQUIRE s.key IS UNIQUE
    """,
    """
    CREATE CONSTRAINT business_role_name IF NOT EXISTS
    FOR (r:BusinessRole)
    REQUIRE r.name IS UNIQUE
    """,
    """
    CREATE CONSTRAINT master_data_name IF NOT EXISTS
    FOR (m:MasterDataObject)
    REQUIRE m.name IS UNIQUE
    """,
    """
    CREATE CONSTRAINT fiori_app_name IF NOT EXISTS
    FOR (a:FioriApp)
    REQUIRE a.name IS UNIQUE
    """,
    """
    CREATE CONSTRAINT process_step_key IF NOT EXISTS
    FOR (p:ProcessStep)
    REQUIRE p.key IS UNIQUE
    """,
    """
    CREATE CONSTRAINT setup_activity_key IF NOT EXISTS
    FOR (c:SetupActivity)
    REQUIRE c.key IS UNIQUE
    """,
    """
    CREATE CONSTRAINT integration_signal_name IF NOT EXISTS
    FOR (i:IntegrationSignal)
    REQUIRE i.name IS UNIQUE
    """,
    """
    CREATE INDEX scope_item_code_idx IF NOT EXISTS
    FOR (s:ScopeItem)
    ON (s.code)
    """,
    """
    CREATE INDEX scope_item_title_idx IF NOT EXISTS
    FOR (s:ScopeItem)
    ON (s.title)
    """,
]


def initialize_graph_schema() -> dict:
    driver = get_neo4j_driver()

    executed = []

    try:
        with driver.session(database=config.neo4j_database) as session:
            for statement in GRAPH_SCHEMA_STATEMENTS:
                session.run(statement)
                executed.append(statement.strip())

        return {
            "status": "SUCCESS",
            "executed_count": len(executed),
            "executed": executed,
        }

    finally:
        driver.close()
