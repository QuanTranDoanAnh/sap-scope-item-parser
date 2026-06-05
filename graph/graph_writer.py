from typing import Any

from models.scope_item import ScopeItem
from graph.neo4j_client import get_neo4j_driver
from core.config import config


def make_scope_item_key(
    scope_item_code: str,
    country: str | None,
    release_version: str | None,
) -> str:
    return f"{scope_item_code}|{country or ''}|{release_version or ''}"


def clean_values(values: list[str]) -> list[str]:
    seen = set()
    result = []

    for value in values:
        cleaned = " ".join(str(value).split()).strip()

        if not cleaned:
            continue

        key = cleaned.lower()

        if key not in seen:
            seen.add(key)
            result.append(cleaned)

    return result


class Neo4jGraphWriter:
    def __init__(self):
        self.driver = get_neo4j_driver()
        self.database = config.neo4j_database

    def close(self) -> None:
        self.driver.close()

    def clear_graph(self) -> None:
        with self.driver.session(database=self.database) as session:
            session.run("MATCH (n) DETACH DELETE n")

    def write_scope_items(
        self, scope_items: list[ScopeItem], batch_size: int = 100
    ) -> dict:
        rows = [self._scope_item_to_graph_row(item) for item in scope_items]

        total_scope_items = 0
        total_roles = 0
        total_master_data = 0
        total_apps = 0
        total_steps = 0
        total_setup_activities = 0
        total_dependencies = 0
        total_integration_signals = 0

        with self.driver.session(database=self.database) as session:
            for start in range(0, len(rows), batch_size):
                batch = rows[start : start + batch_size]

                session.execute_write(self._write_scope_item_batch, batch)

                total_scope_items += len(batch)
                total_roles += sum(len(row["roles"]) for row in batch)
                total_master_data += sum(len(row["master_data"]) for row in batch)
                total_apps += sum(len(row["apps"]) for row in batch)
                total_steps += sum(len(row["process_steps"]) for row in batch)
                total_setup_activities += sum(
                    len(row["setup_activities"]) for row in batch
                )
                total_dependencies += sum(len(row["dependencies"]) for row in batch)
                total_integration_signals += sum(
                    len(row["integration_signals"]) for row in batch
                )

        return {
            "scope_items": total_scope_items,
            "roles": total_roles,
            "master_data": total_master_data,
            "apps": total_apps,
            "process_steps": total_steps,
            "setup_activities": total_setup_activities,
            "dependencies": total_dependencies,
            "integration_signals": total_integration_signals,
            "message": "Neo4j graph write completed.",
        }

    def _scope_item_to_graph_row(self, item: ScopeItem) -> dict[str, Any]:
        scope_key = make_scope_item_key(
            item.scope_item_id,
            item.country,
            item.release_version,
        )

        process_steps = []

        for index, step in enumerate(clean_values(item.process_steps)):
            process_steps.append(
                {
                    "key": f"{scope_key}|STEP|{index + 1}",
                    "name": step,
                    "sequence_no": index + 1,
                }
            )

        setup_activities = []

        for index, activity in enumerate(clean_values(item.setup_activities)):
            setup_activities.append(
                {
                    "key": f"{scope_key}|SETUP|{index + 1}",
                    "name": activity,
                    "sequence_no": index + 1,
                }
            )

        dependencies = []

        for dependency_code in clean_values(item.dependencies):
            if dependency_code == item.scope_item_id:
                continue

            dependencies.append(
                {
                    "key": make_scope_item_key(
                        dependency_code,
                        item.country,
                        item.release_version,
                    ),
                    "code": dependency_code,
                }
            )

        return {
            "key": scope_key,
            "code": item.scope_item_id,
            "title": item.title,
            "country": item.country or "",
            "release_version": item.release_version or "",
            "language": item.language or "",
            "purpose": item.purpose,
            "confidence": item.confidence,
            "accounting_impact": item.accounting_impact,
            "document_count": len(item.documents),
            "roles": clean_values(item.roles),
            "master_data": clean_values(item.master_data),
            "apps": clean_values(item.apps),
            "process_steps": process_steps,
            "setup_activities": setup_activities,
            "dependencies": dependencies,
            "integration_signals": clean_values(item.integration_signals),
        }

    @staticmethod
    def _write_scope_item_batch(tx, rows: list[dict]) -> None:
        tx.run(
            """
            UNWIND $rows AS row

            MERGE (s:ScopeItem {key: row.key})
            SET
                s.code = row.code,
                s.title = row.title,
                s.country = row.country,
                s.release_version = row.release_version,
                s.language = row.language,
                s.purpose = row.purpose,
                s.confidence = row.confidence,
                s.accounting_impact = row.accounting_impact,
                s.document_count = row.document_count,
                s.updated_at = datetime()

            FOREACH (roleName IN row.roles |
                MERGE (r:BusinessRole {name: roleName})
                MERGE (s)-[:REQUIRES_ROLE]->(r)
            )

            FOREACH (mdName IN row.master_data |
                MERGE (m:MasterDataObject {name: mdName})
                MERGE (s)-[:REQUIRES_MASTER_DATA]->(m)
            )

            FOREACH (appName IN row.apps |
                MERGE (a:FioriApp {name: appName})
                MERGE (s)-[:USES_APP]->(a)
            )

            FOREACH (signalName IN row.integration_signals |
                MERGE (i:IntegrationSignal {name: signalName})
                MERGE (s)-[:HAS_INTEGRATION_SIGNAL]->(i)
            )
            """,
            rows=rows,
        )

        tx.run(
            """
            UNWIND $rows AS row
            MATCH (s:ScopeItem {key: row.key})

            UNWIND row.process_steps AS step
            MERGE (p:ProcessStep {key: step.key})
            SET
                p.name = step.name,
                p.sequence_no = step.sequence_no

            MERGE (s)-[rel:HAS_PROCESS_STEP]->(p)
            SET rel.sequence_no = step.sequence_no
            """,
            rows=rows,
        )

        tx.run(
            """
            UNWIND $rows AS row
            MATCH (s:ScopeItem {key: row.key})

            UNWIND row.setup_activities AS activity
            MERGE (c:SetupActivity {key: activity.key})
            SET
                c.name = activity.name,
                c.sequence_no = activity.sequence_no

            MERGE (s)-[rel:NEEDS_SETUP_ACTIVITY]->(c)
            SET rel.sequence_no = activity.sequence_no
            """,
            rows=rows,
        )

        tx.run(
            """
            UNWIND $rows AS row
            MATCH (s:ScopeItem {key: row.key})

            UNWIND row.dependencies AS dep
            MERGE (d:ScopeItem {key: dep.key})
            ON CREATE SET
                d.code = dep.code,
                d.country = row.country,
                d.release_version = row.release_version,
                d.stub = true

            MERGE (s)-[:DEPENDS_ON]->(d)
            """,
            rows=rows,
        )

    def get_graph_summary(self) -> dict:
        query = """
        MATCH (n)
        RETURN labels(n)[0] AS label, count(n) AS count
        ORDER BY label
        """

        rel_query = """
        MATCH ()-[r]->()
        RETURN type(r) AS relationship, count(r) AS count
        ORDER BY relationship
        """

        with self.driver.session(database=self.database) as session:
            node_rows = session.run(query).data()
            rel_rows = session.run(rel_query).data()

        return {
            "nodes": node_rows,
            "relationships": rel_rows,
        }

    def find_scope_item_neighborhood(
        self, scope_item_code: str, limit: int = 100
    ) -> list[dict]:
        query = """
        MATCH (s:ScopeItem {code: $scope_item_code})
        OPTIONAL MATCH path = (s)-[r]->(n)
        RETURN
            s.code AS source_code,
            s.title AS source_title,
            type(r) AS relationship,
            labels(n)[0] AS target_label,
            coalesce(n.name, n.code, n.title) AS target_name
        LIMIT $limit
        """

        with self.driver.session(database=self.database) as session:
            return session.run(
                query,
                scope_item_code=scope_item_code,
                limit=limit,
            ).data()
