from typing import Any

from db.supabase_client import get_supabase_client
from models.chunk import ScopeItemChunk


class VectorRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def get_scope_item_uuid_map(self) -> dict[tuple[str, str, str], str]:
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

    def get_document_uuid_map(self) -> dict[tuple[str, str], str]:
        result = (
            self.client.table("documents")
            .select("id, scope_item_code, file_name")
            .execute()
        )

        rows = result.data or []

        return {
            (
                row["scope_item_code"],
                row["file_name"],
            ): row["id"]
            for row in rows
        }

    def delete_chunks_for_scope_items(self, scope_item_codes: list[str]) -> None:
        for code in scope_item_codes:
            (
                self.client.table("scope_item_chunks")
                .delete()
                .eq("scope_item_code", code)
                .execute()
            )

    def insert_chunks(self, chunks: list[ScopeItemChunk]) -> None:
        if not chunks:
            return

        scope_item_uuid_map = self.get_scope_item_uuid_map()
        document_uuid_map = self.get_document_uuid_map()

        rows: list[dict[str, Any]] = []

        for chunk in chunks:
            scope_item_uuid = scope_item_uuid_map.get(
                (
                    chunk.scope_item_code,
                    chunk.country or "",
                    chunk.release_version or "",
                )
            )

            document_uuid = None
            if chunk.source_file_name:
                document_uuid = document_uuid_map.get(
                    (
                        chunk.scope_item_code,
                        chunk.source_file_name,
                    )
                )

            rows.append(
                {
                    "scope_item_id": scope_item_uuid,
                    "document_id": document_uuid,
                    "scope_item_code": chunk.scope_item_code,
                    "title": chunk.title,
                    "country": chunk.country or "",
                    "release_version": chunk.release_version or "",
                    "chunk_type": chunk.chunk_type,
                    "chunk_text": chunk.chunk_text,
                    "chunk_index": chunk.chunk_index,
                    "source_file_name": chunk.source_file_name,
                    "document_type": chunk.document_type,
                    "metadata": chunk.metadata,
                    "embedding": chunk.embedding,
                }
            )

        # Supabase insert can fail if the batch is too large.
        batch_size = 100

        for start in range(0, len(rows), batch_size):
            batch = rows[start : start + batch_size]
            self.client.table("scope_item_chunks").insert(batch).execute()

    def semantic_search(
        self,
        query_embedding: list[float],
        match_count: int = 10,
    ) -> list[dict]:
        result = self.client.rpc(
            "match_scope_item_chunks",
            {
                "query_embedding": query_embedding,
                "match_count": match_count,
            },
        ).execute()

        return result.data or []
