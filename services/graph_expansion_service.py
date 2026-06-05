from graph.neo4j_client import get_neo4j_driver
from core.config import config


class GraphExpansionService:
    def __init__(self):
        self.driver = get_neo4j_driver()
        self.database = config.neo4j_database

    def close(self) -> None:
        self.driver.close()

    def expand_scope_item(self, scope_item_code: str, limit: int = 100) -> dict:
        query = """
        MATCH (s:ScopeItem {code: $scope_item_code})

        OPTIONAL MATCH (s)-[:REQUIRES_ROLE]->(r:BusinessRole)
        WITH s, collect(DISTINCT r.name) AS roles

        OPTIONAL MATCH (s)-[:USES_APP]->(a:FioriApp)
        WITH s, roles, collect(DISTINCT a.name) AS apps

        OPTIONAL MATCH (s)-[:REQUIRES_MASTER_DATA]->(m:MasterDataObject)
        WITH s, roles, apps, collect(DISTINCT m.name) AS master_data

        OPTIONAL MATCH (s)-[:HAS_PROCESS_STEP]->(p:ProcessStep)
        WITH s, roles, apps, master_data,
             collect(DISTINCT {name: p.name, sequence_no: p.sequence_no}) AS process_steps

        OPTIONAL MATCH (s)-[:NEEDS_SETUP_ACTIVITY]->(c:SetupActivity)
        WITH s, roles, apps, master_data, process_steps,
             collect(DISTINCT c.name) AS setup_activities

        OPTIONAL MATCH (s)-[:HAS_INTEGRATION_SIGNAL]->(i:IntegrationSignal)
        WITH s, roles, apps, master_data, process_steps, setup_activities,
             collect(DISTINCT i.name) AS integration_signals

        OPTIONAL MATCH (s)-[:DEPENDS_ON]->(d:ScopeItem)
        WITH s, roles, apps, master_data, process_steps, setup_activities, integration_signals,
             collect(DISTINCT {code: d.code, title: d.title}) AS dependencies

        RETURN
            s.code AS scope_item_code,
            s.title AS title,
            s.country AS country,
            s.release_version AS release_version,
            s.purpose AS purpose,
            s.accounting_impact AS accounting_impact,
            roles,
            apps,
            master_data,
            process_steps,
            setup_activities,
            integration_signals,
            dependencies
        LIMIT 1
        """

        with self.driver.session(database=self.database) as session:
            row = session.run(query, scope_item_code=scope_item_code).single()

        if not row:
            return {
                "scope_item_code": scope_item_code,
                "found": False,
            }

        data = dict(row)
        data["found"] = True

        process_steps = data.get("process_steps") or []
        process_steps = [step for step in process_steps if step.get("name")]
        process_steps = sorted(
            process_steps,
            key=lambda x: x.get("sequence_no") or 9999,
        )

        data["process_steps"] = process_steps

        return data

    def find_related_scope_items(
        self, scope_item_code: str, limit: int = 10
    ) -> list[dict]:
        """
        Memory-safe related Scope Item lookup.

        Instead of doing many OPTIONAL MATCH clauses in one query, this query:
        1. Starts from one ScopeItem
        2. Traverses only selected relationship types
        3. Looks for other ScopeItems sharing the same neighbor node
        4. Aggregates by related ScopeItem
        5. Limits the result
        """

        query = """
        MATCH (s:ScopeItem {code: $scope_item_code})
        MATCH (s)-[r1:REQUIRES_ROLE|USES_APP|REQUIRES_MASTER_DATA|HAS_INTEGRATION_SIGNAL]->(shared)<-[r2:REQUIRES_ROLE|USES_APP|REQUIRES_MASTER_DATA|HAS_INTEGRATION_SIGNAL]-(other:ScopeItem)
        WHERE other.code <> s.code

        WITH
            other,
            count(DISTINCT shared) AS shared_entity_count,
            collect(DISTINCT labels(shared)[0] + ':' + coalesce(shared.name, shared.code, shared.title, ''))[0..10] AS shared_entities

        RETURN
            other.code AS scope_item_code,
            other.title AS title,
            other.country AS country,
            other.release_version AS release_version,
            shared_entity_count AS graph_overlap_score,
            shared_entities AS shared_entities
        ORDER BY graph_overlap_score DESC
        LIMIT $limit
        """

        with self.driver.session(database=self.database) as session:
            rows = session.run(
                query,
                scope_item_code=scope_item_code,
                limit=limit,
            ).data()

        return rows

    def calculate_graph_score(self, expansion: dict, requirement_text: str) -> float:
        """
        Lightweight graph score based on whether graph entities appear in the requirement.
        This is deliberately simple for MVP-6.
        """
        if not expansion.get("found"):
            return 0.0

        requirement_lower = requirement_text.lower()

        score = 0.0

        roles = expansion.get("roles") or []
        apps = expansion.get("apps") or []
        master_data = expansion.get("master_data") or []
        process_steps = expansion.get("process_steps") or []
        setup_activities = expansion.get("setup_activities") or []
        integration_signals = expansion.get("integration_signals") or []

        for role in roles:
            if role and role.lower() in requirement_lower:
                score += 0.08

        for app in apps:
            if app and app.lower() in requirement_lower:
                score += 0.08

        for md in master_data:
            if md and md.lower() in requirement_lower:
                score += 0.07

        for step in process_steps:
            name = step.get("name", "")
            if name and name.lower() in requirement_lower:
                score += 0.10

        for activity in setup_activities:
            if activity and activity.lower() in requirement_lower:
                score += 0.06

        for signal in integration_signals:
            if signal and signal.lower() in requirement_lower:
                score += 0.10

        if expansion.get("accounting_impact"):
            accounting_keywords = [
                "accounting",
                "journal entry",
                "ap",
                "accounts payable",
                "invoice",
                "billing",
                "g/l",
                "general ledger",
            ]
            if any(keyword in requirement_lower for keyword in accounting_keywords):
                score += 0.15

        # Basic process-step count signal
        # Avoid giving generic points just because a scope item has many steps/roles/apps.
        # This makes many scope items receive the same graph score.
        #
        # if len(process_steps) >= 5:
        #     score += 0.10
        #
        # if len(roles) >= 3:
        #     score += 0.05
        #
        # if len(apps) >= 2:
        #     score += 0.05

        return min(score, 1.0)
