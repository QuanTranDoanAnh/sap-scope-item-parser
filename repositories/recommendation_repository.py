import json
from typing import Any

from db.supabase_client import get_supabase_client


def make_json_safe(value: Any) -> Any:
    try:
        json.dumps(value)
        return value
    except TypeError:
        return json.loads(json.dumps(value, default=str))


class RecommendationRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def create_session(
        self,
        session_name: str,
        requirement_text: str,
        semantic_match_count: int,
        top_scope_items: int,
        created_by: str | None = None,
        project_id: str | None = None,
    ) -> str:
        payload = {
            "session_name": session_name,
            "requirement_text": requirement_text,
            "semantic_match_count": semantic_match_count,
            "top_scope_items": top_scope_items,
            "created_by": created_by,
            "project_id": project_id,
            "status": "DRAFT",
        }

        result = self.client.table("recommendation_sessions").insert(payload).execute()

        return result.data[0]["id"]

    def insert_candidates(
        self,
        session_id: str,
        candidates: list[dict[str, Any]],
    ) -> None:
        rows = []

        for item in candidates:
            rows.append(
                {
                    "session_id": session_id,
                    "scope_item_code": item.get("Scope Item ID"),
                    "title": item.get("Title"),
                    "country": item.get("Country"),
                    "release_version": item.get("Release"),
                    "final_score": item.get("Final Score"),
                    "semantic_score": item.get("Semantic Score"),
                    "lexical_score": item.get("Lexical Score"),
                    "graph_score": item.get("Graph Score"),
                    "rule_boost": item.get("Rule Boost"),
                    "recall_source": item.get("Recall Source"),
                    "matched_intents": ", ".join(item.get("Matched Intents", [])),
                    "best_chunk_type": item.get("Best Chunk Type"),
                    "source_file": item.get("Source File"),
                    "document_type": item.get("Document Type"),
                    "best_evidence": item.get("Best Evidence"),
                    "graph_context": make_json_safe(item.get("Graph Context") or {}),
                    "related_scope_items": make_json_safe(
                        item.get("Related Scope Items") or []
                    ),
                    "supporting_segments": make_json_safe(
                        item.get("Supporting Segments") or []
                    ),
                    "review_status": "PENDING",
                }
            )

        if rows:
            self.client.table("recommendation_candidates").insert(rows).execute()

    def create_session_with_candidates(
        self,
        session_name: str,
        requirement_text: str,
        semantic_match_count: int,
        top_scope_items: int,
        candidates: list[dict[str, Any]],
        created_by: str | None = None,
        project_id: str | None = None,
    ) -> str:
        session_id = self.create_session(
            session_name=session_name,
            requirement_text=requirement_text,
            semantic_match_count=semantic_match_count,
            top_scope_items=top_scope_items,
            created_by=created_by,
            project_id=project_id,
        )

        self.insert_candidates(
            session_id=session_id,
            candidates=candidates,
        )

        return session_id

    def list_sessions(self, limit: int = 50) -> list[dict]:
        result = (
            self.client.table("recommendation_sessions")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        return result.data or []

    def get_session(self, session_id: str) -> dict | None:
        result = (
            self.client.table("recommendation_sessions")
            .select("*")
            .eq("id", session_id)
            .single()
            .execute()
        )

        return result.data

    def list_candidates(self, session_id: str) -> list[dict]:
        result = (
            self.client.table("recommendation_candidates")
            .select("*")
            .eq("session_id", session_id)
            .order("final_score", desc=True)
            .execute()
        )

        return result.data or []

    def update_candidate_review(
        self,
        candidate_id: str,
        review_status: str,
        consultant_comment: str | None = None,
        assumptions: str | None = None,
        exclusions: str | None = None,
        complexity_override: str | None = None,
        effort_low_override: float | None = None,
        effort_high_override: float | None = None,
    ) -> None:
        payload = {
            "review_status": review_status,
            "consultant_comment": consultant_comment,
            "assumptions": assumptions,
            "exclusions": exclusions,
            "complexity_override": complexity_override,
            "effort_low_override": effort_low_override,
            "effort_high_override": effort_high_override,
        }

        (
            self.client.table("recommendation_candidates")
            .update(payload)
            .eq("id", candidate_id)
            .execute()
        )

    def update_session_status(self, session_id: str, status: str) -> None:
        (
            self.client.table("recommendation_sessions")
            .update({"status": status})
            .eq("id", session_id)
            .execute()
        )

    def bulk_update_candidates_review_status(
        self,
        session_id: str,
        candidate_ids: list[str],
        review_status: str,
    ) -> None:
        if not candidate_ids:
            raise ValueError("No candidate IDs provided for bulk update.")

        (
            self.client.table("recommendation_candidates")
            .update({"review_status": review_status})
            .eq("session_id", session_id)
            .in_("id", candidate_ids)
            .execute()
        )

    def bulk_update_all_candidates_review_status(
        self,
        session_id: str,
        review_status: str,
        only_pending: bool = False,
    ) -> None:
        query = (
            self.client.table("recommendation_candidates")
            .update({"review_status": review_status})
            .eq("session_id", session_id)
        )

        if only_pending:
            query = query.eq("review_status", "PENDING")

        query.execute()

    def list_sessions_by_project(
        self,
        project_id: str,
        limit: int = 100,
    ) -> list[dict]:
        result = (
            self.client.table("recommendation_sessions")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        return result.data or []
