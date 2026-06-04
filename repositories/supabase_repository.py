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
