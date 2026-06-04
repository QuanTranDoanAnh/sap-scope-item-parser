from typing import Any
from uuid import UUID

from db.supabase_client import get_supabase_client
from models.scope_item import ScopeItem


class SupabaseRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def create_uploaded_package(
        self,
        package_name: str,
        source_file_name: str | None,
        total_documents: int,
        total_scope_items: int,
    ) -> str:
        payload = {
            "package_name": package_name,
            "source_file_name": source_file_name,
            "total_documents": total_documents,
            "total_scope_items": total_scope_items,
        }

        result = self.client.table("uploaded_packages").insert(payload).execute()

        return result.data[0]["id"]

    def upsert_scope_item(
        self,
        item: ScopeItem,
        source_package_id: str | None = None,
    ) -> str:
        payload = {
            "scope_item_code": item.scope_item_id,
            "title": item.title,
            "release_version": item.release_version or "",
            "country": item.country or "",
            "language": item.language or "",
            "purpose": item.purpose,
            "accounting_impact": item.accounting_impact,
            "confidence": item.confidence,
            "source_package_id": source_package_id,
        }

        result = (
            self.client.table("scope_items")
            .upsert(
                payload,
                on_conflict="scope_item_code,country,release_version",
            )
            .execute()
        )

        return result.data[0]["id"]

    def delete_child_entities(self, scope_item_uuid: str) -> None:
        child_tables = [
            "scope_item_roles",
            "scope_item_master_data",
            "scope_item_process_steps",
            "scope_item_apps",
            "scope_item_setup_activities",
            "scope_item_dependencies",
            "scope_item_integration_signals",
        ]

        for table in child_tables:
            (
                self.client.table(table)
                .delete()
                .eq("scope_item_id", scope_item_uuid)
                .execute()
            )

    def insert_documents(
        self,
        item: ScopeItem,
        scope_item_uuid: str,
        source_package_id: str | None = None,
    ) -> None:
        # Remove old documents for this scope item to avoid duplicate loads
        (
            self.client.table("documents")
            .delete()
            .eq("scope_item_id", scope_item_uuid)
            .execute()
        )

        rows = []

        for doc in item.documents:
            rows.append(
                {
                    "scope_item_id": scope_item_uuid,
                    "source_package_id": source_package_id,
                    "file_name": doc.file_name,
                    "file_path": doc.file_path,
                    "file_extension": doc.file_extension,
                    "document_type": doc.document_type.value,
                    "scope_item_code": doc.scope_item_id,
                    "release_version": doc.release_version or "",
                    "language": doc.language or "",
                    "country": doc.country or "",
                    "raw_text": doc.raw_text,
                    "text_length": doc.text_length,
                    "extraction_status": doc.extraction_status,
                    "extraction_error": doc.extraction_error,
                }
            )

        if rows:
            self.client.table("documents").insert(rows).execute()

    def insert_child_entities(self, item: ScopeItem, scope_item_uuid: str) -> None:
        self.delete_child_entities(scope_item_uuid)

        self._insert_simple_rows(
            table="scope_item_roles",
            scope_item_uuid=scope_item_uuid,
            column_name="role_name",
            values=item.roles,
        )

        self._insert_simple_rows(
            table="scope_item_master_data",
            scope_item_uuid=scope_item_uuid,
            column_name="master_data_name",
            values=item.master_data,
        )

        self._insert_ordered_rows(
            table="scope_item_process_steps",
            scope_item_uuid=scope_item_uuid,
            column_name="step_name",
            values=item.process_steps,
        )

        self._insert_simple_rows(
            table="scope_item_apps",
            scope_item_uuid=scope_item_uuid,
            column_name="app_name",
            values=item.apps,
        )

        self._insert_ordered_rows(
            table="scope_item_setup_activities",
            scope_item_uuid=scope_item_uuid,
            column_name="activity_name",
            values=item.setup_activities,
        )

        self._insert_simple_rows(
            table="scope_item_dependencies",
            scope_item_uuid=scope_item_uuid,
            column_name="dependency_code",
            values=item.dependencies,
        )

        self._insert_simple_rows(
            table="scope_item_integration_signals",
            scope_item_uuid=scope_item_uuid,
            column_name="signal_name",
            values=item.integration_signals,
        )

    def _insert_simple_rows(
        self,
        table: str,
        scope_item_uuid: str,
        column_name: str,
        values: list[str],
    ) -> None:
        rows = [
            {
                "scope_item_id": scope_item_uuid,
                column_name: value,
            }
            for value in values
            if value
        ]

        if rows:
            self.client.table(table).insert(rows).execute()

    def _insert_ordered_rows(
        self,
        table: str,
        scope_item_uuid: str,
        column_name: str,
        values: list[str],
    ) -> None:
        rows = [
            {
                "scope_item_id": scope_item_uuid,
                column_name: value,
                "sequence_no": index + 1,
            }
            for index, value in enumerate(values)
            if value
        ]

        if rows:
            self.client.table(table).insert(rows).execute()

    def save_scope_item_knowledge_base(
        self,
        scope_items: list[ScopeItem],
        package_name: str = "local_streamlit_import",
        source_file_name: str | None = None,
    ) -> str:
        total_documents = sum(len(item.documents) for item in scope_items)

        package_id = self.create_uploaded_package(
            package_name=package_name,
            source_file_name=source_file_name,
            total_documents=total_documents,
            total_scope_items=len(scope_items),
        )

        for item in scope_items:
            scope_item_uuid = self.upsert_scope_item(
                item,
                source_package_id=package_id,
            )

            self.insert_documents(
                item,
                scope_item_uuid=scope_item_uuid,
                source_package_id=package_id,
            )

            self.insert_child_entities(
                item,
                scope_item_uuid=scope_item_uuid,
            )

        return package_id

    def fetch_scope_items_summary(self) -> list[dict[str, Any]]:
        result = (
            self.client.table("scope_items")
            .select("*")
            .order("scope_item_code")
            .execute()
        )

        return result.data or []

    def fetch_package_summary(self) -> list[dict[str, Any]]:
        result = (
            self.client.table("uploaded_packages")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return result.data or []

    def _insert_in_batches(
        self,
        table: str,
        rows: list[dict],
        batch_size: int = 500,
    ) -> None:
        if not rows:
            return

        for start in range(0, len(rows), batch_size):
            batch = rows[start : start + batch_size]
            self.client.table(table).insert(batch).execute()

    def _fetch_scope_item_uuid_map(self) -> dict[tuple[str, str, str], str]:
        result = (
            self.client.table("scope_items")
            .select("id, scope_item_code, country, release_version")
            .execute()
        )

        rows = result.data or []

        return {
            (
                row["scope_item_code"],
                row.get("country") or "",
                row.get("release_version") or "",
            ): row["id"]
            for row in rows
        }

    def save_scope_item_knowledge_base_bulk(
        self,
        scope_items: list[ScopeItem],
        package_name: str = "bulk_streamlit_import",
        source_file_name: str | None = None,
        include_raw_text: bool = False,
    ) -> str:
        total_documents = sum(len(item.documents) for item in scope_items)

        package_id = self.create_uploaded_package(
            package_name=package_name,
            source_file_name=source_file_name,
            total_documents=total_documents,
            total_scope_items=len(scope_items),
        )

        scope_item_rows = []

        for item in scope_items:
            scope_item_rows.append(
                {
                    "scope_item_code": item.scope_item_id,
                    "title": item.title,
                    "release_version": item.release_version or "",
                    "country": item.country or "",
                    "language": item.language or "",
                    "purpose": item.purpose,
                    "accounting_impact": item.accounting_impact,
                    "confidence": item.confidence,
                    "source_package_id": package_id,
                }
            )

        self.client.table("scope_items").upsert(
            scope_item_rows,
            on_conflict="scope_item_code,country,release_version",
        ).execute()

        scope_item_uuid_map = self._fetch_scope_item_uuid_map()

        document_rows = []
        role_rows = []
        master_data_rows = []
        process_step_rows = []
        app_rows = []
        setup_rows = []
        dependency_rows = []
        integration_rows = []

        for item in scope_items:
            key = (
                item.scope_item_id,
                item.country or "",
                item.release_version or "",
            )

            scope_item_uuid = scope_item_uuid_map.get(key)

            if not scope_item_uuid:
                continue

            for doc in item.documents:
                document_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "source_package_id": package_id,
                        "file_name": doc.file_name,
                        "file_path": doc.file_path,
                        "file_extension": doc.file_extension,
                        "document_type": doc.document_type.value,
                        "scope_item_code": doc.scope_item_id,
                        "release_version": doc.release_version or "",
                        "language": doc.language or "",
                        "country": doc.country or "",
                        "raw_text": doc.raw_text if include_raw_text else None,
                        "text_length": doc.text_length,
                        "extraction_status": doc.extraction_status,
                        "extraction_error": doc.extraction_error,
                    }
                )

            for role in item.roles:
                role_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "role_name": role,
                    }
                )

            for master_data in item.master_data:
                master_data_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "master_data_name": master_data,
                    }
                )

            for index, step in enumerate(item.process_steps):
                process_step_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "step_name": step,
                        "sequence_no": index + 1,
                    }
                )

            for app in item.apps:
                app_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "app_name": app,
                    }
                )

            for index, activity in enumerate(item.setup_activities):
                setup_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "activity_name": activity,
                        "sequence_no": index + 1,
                    }
                )

            for dependency in item.dependencies:
                dependency_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "dependency_code": dependency,
                    }
                )

            for signal in item.integration_signals:
                integration_rows.append(
                    {
                        "scope_item_id": scope_item_uuid,
                        "signal_name": signal,
                    }
                )

        self._insert_in_batches("documents", document_rows, batch_size=300)
        self._insert_in_batches("scope_item_roles", role_rows, batch_size=500)
        self._insert_in_batches(
            "scope_item_master_data", master_data_rows, batch_size=500
        )
        self._insert_in_batches(
            "scope_item_process_steps", process_step_rows, batch_size=500
        )
        self._insert_in_batches("scope_item_apps", app_rows, batch_size=500)
        self._insert_in_batches(
            "scope_item_setup_activities", setup_rows, batch_size=500
        )
        self._insert_in_batches(
            "scope_item_dependencies", dependency_rows, batch_size=500
        )
        self._insert_in_batches(
            "scope_item_integration_signals", integration_rows, batch_size=500
        )

        return package_id
