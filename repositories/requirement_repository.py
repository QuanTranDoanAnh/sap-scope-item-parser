import json
from typing import Any

from db.supabase_client import get_supabase_client
from models.requirement import ExtractedRequirement


def make_json_safe(value: Any) -> Any:
    try:
        json.dumps(value)
        return value
    except TypeError:
        return json.loads(json.dumps(value, default=str))


class RequirementRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def create_extraction_session(
        self,
        session_name: str,
        source_file_name: str | None,
        source_type: str,
        raw_text: str,
        extraction_method: str,
        created_by: str | None = None,
        project_id: str | None = None,
    ) -> str:
        payload = {
            "session_name": session_name,
            "source_file_name": source_file_name,
            "source_type": source_type,
            "raw_text": raw_text,
            "extraction_method": extraction_method,
            "created_by": created_by,
            "project_id": project_id,
        }

        result = (
            self.client.table("requirement_extraction_sessions")
            .insert(payload)
            .execute()
        )

        if not result.data:
            raise RuntimeError("Failed to create requirement extraction session.")

        return result.data[0]["id"]

    def insert_extracted_requirements(
        self,
        extraction_session_id: str,
        requirements: list[ExtractedRequirement],
    ) -> None:
        rows: list[dict[str, Any]] = []

        for req in requirements:
            rows.append(
                {
                    "extraction_session_id": extraction_session_id,
                    "requirement_code": req.requirement_code,
                    "business_area": req.business_area,
                    "process_name": req.process_name,
                    "requirement_text": req.requirement_text,
                    "keywords": req.keywords,
                    "priority": req.priority,
                    "source_excerpt": req.source_excerpt,
                    "extraction_method": req.extraction_method,
                    "confidence": req.confidence,
                    "review_status": "PENDING",
                }
            )

        if rows:
            self.client.table("extracted_requirements").insert(rows).execute()

    def save_extraction_result(
        self,
        session_name: str,
        source_file_name: str | None,
        source_type: str,
        raw_text: str,
        extraction_method: str,
        requirements: list[ExtractedRequirement],
        created_by: str | None = None,
        project_id: str | None = None,
    ) -> str:
        session_id = self.create_extraction_session(
            session_name=session_name,
            source_file_name=source_file_name,
            source_type=source_type,
            raw_text=raw_text,
            extraction_method=extraction_method,
            created_by=created_by,
            project_id=project_id,
        )

        self.insert_extracted_requirements(
            extraction_session_id=session_id,
            requirements=requirements,
        )

        return session_id

    def list_extraction_sessions(self, limit: int = 100) -> list[dict]:
        result = (
            self.client.table("requirement_extraction_sessions")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        return result.data or []

    def list_requirements(self, extraction_session_id: str) -> list[dict]:
        result = (
            self.client.table("extracted_requirements")
            .select("*")
            .eq("extraction_session_id", extraction_session_id)
            .order("requirement_code")
            .execute()
        )

        return result.data or []

    def get_extraction_session(self, extraction_session_id: str) -> dict | None:
        result = (
            self.client.table("requirement_extraction_sessions")
            .select("*")
            .eq("id", extraction_session_id)
            .single()
            .execute()
        )

        return result.data

    def list_confirmed_or_pending_requirements(
        self,
        extraction_session_id: str,
    ) -> list[dict]:
        result = (
            self.client.table("extracted_requirements")
            .select("*")
            .eq("extraction_session_id", extraction_session_id)
            .in_("review_status", ["PENDING", "CONFIRMED"])
            .order("requirement_code")
            .execute()
        )

        return result.data or []

    def delete_requirement_scope_matches(
        self,
        extraction_session_id: str,
    ) -> None:
        (
            self.client.table("requirement_scope_item_matches")
            .delete()
            .eq("extraction_session_id", extraction_session_id)
            .execute()
        )

    def insert_requirement_scope_matches(
        self,
        extraction_session_id: str,
        matches: list[dict[str, Any]],
        recommendation_session_id: str | None = None,
    ) -> None:
        rows = []

        for match in matches:
            rows.append(
                {
                    "extraction_session_id": extraction_session_id,
                    "extracted_requirement_id": match.get("extracted_requirement_id"),
                    "recommendation_session_id": recommendation_session_id,
                    "requirement_code": match.get("requirement_code"),
                    "requirement_text": match.get("requirement_text"),
                    "business_area": match.get("business_area"),
                    "process_name": match.get("process_name"),
                    "scope_item_code": match.get("scope_item_code"),
                    "title": match.get("title"),
                    "country": match.get("country") or "",
                    "release_version": match.get("release_version") or "",
                    "final_score": match.get("final_score"),
                    "semantic_score": match.get("semantic_score"),
                    "lexical_score": match.get("lexical_score"),
                    "graph_score": match.get("graph_score"),
                    "rule_boost": match.get("rule_boost"),
                    "recall_source": match.get("recall_source"),
                    "matched_intents": match.get("matched_intents"),
                    "best_chunk_type": match.get("best_chunk_type"),
                    "source_file": match.get("source_file"),
                    "document_type": match.get("document_type"),
                    "best_evidence": match.get("best_evidence"),
                    "graph_context": make_json_safe(match.get("graph_context") or {}),
                    "related_scope_items": make_json_safe(
                        match.get("related_scope_items") or []
                    ),
                }
            )

        if rows:
            self.client.table("requirement_scope_item_matches").insert(rows).execute()

    def list_requirement_scope_matches(
        self,
        extraction_session_id: str,
    ) -> list[dict]:
        result = (
            self.client.table("requirement_scope_item_matches")
            .select("*")
            .eq("extraction_session_id", extraction_session_id)
            .order("requirement_code")
            .execute()
        )

        return result.data or []

    def list_all_requirements(
        self,
        extraction_session_id: str,
    ) -> list[dict]:
        result = (
            self.client.table("extracted_requirements")
            .select("*")
            .eq("extraction_session_id", extraction_session_id)
            .order("requirement_code")
            .execute()
        )

        return result.data or []

    def delete_coverage_snapshots(
        self,
        extraction_session_id: str,
    ) -> None:
        (
            self.client.table("requirement_coverage_snapshots")
            .delete()
            .eq("extraction_session_id", extraction_session_id)
            .execute()
        )

    def save_coverage_snapshots(
        self,
        extraction_session_id: str,
        coverage_rows: list[dict],
    ) -> None:
        import json

        def make_json_safe(value):
            try:
                json.dumps(value)
                return value
            except TypeError:
                return json.loads(json.dumps(value, default=str))

        self.delete_coverage_snapshots(extraction_session_id)

        rows = []

        for row in coverage_rows:
            rows.append(
                {
                    "extraction_session_id": extraction_session_id,
                    "extracted_requirement_id": row.get("extracted_requirement_id"),
                    "requirement_code": row.get("requirement_code"),
                    "business_area": row.get("business_area"),
                    "process_name": row.get("process_name"),
                    "requirement_text": row.get("requirement_text"),
                    "best_scope_item_code": row.get("best_scope_item_code"),
                    "best_scope_item_title": row.get("best_scope_item_title"),
                    "best_score": row.get("best_score"),
                    "match_count": row.get("match_count"),
                    "coverage_status": row.get("coverage_status"),
                    "coverage_reason": row.get("coverage_reason"),
                    "recommended_action": row.get("recommended_action"),
                    "supporting_scope_items": make_json_safe(
                        row.get("supporting_scope_items") or []
                    ),
                }
            )

        if rows:
            self.client.table("requirement_coverage_snapshots").insert(rows).execute()

    def list_coverage_snapshots(
        self,
        extraction_session_id: str,
    ) -> list[dict]:
        result = (
            self.client.table("requirement_coverage_snapshots")
            .select("*")
            .eq("extraction_session_id", extraction_session_id)
            .order("requirement_code")
            .execute()
        )

        return result.data or []

    def delete_fit_gap_snapshots(
        self,
        extraction_session_id: str,
    ) -> None:
        (
            self.client.table("requirement_fit_gap_snapshots")
            .delete()
            .eq("extraction_session_id", extraction_session_id)
            .execute()
        )

    def save_fit_gap_snapshots(
        self,
        extraction_session_id: str,
        fit_gap_rows: list[dict],
    ) -> None:
        import json

        def make_json_safe(value):
            try:
                json.dumps(value)
                return value
            except TypeError:
                return json.loads(json.dumps(value, default=str))

        self.delete_fit_gap_snapshots(extraction_session_id)

        rows = []

        for row in fit_gap_rows:
            rows.append(
                {
                    "extraction_session_id": extraction_session_id,
                    "extracted_requirement_id": row.get("extracted_requirement_id"),
                    "requirement_code": row.get("requirement_code"),
                    "business_area": row.get("business_area"),
                    "process_name": row.get("process_name"),
                    "requirement_text": row.get("requirement_text"),
                    "best_scope_item_code": row.get("best_scope_item_code"),
                    "best_scope_item_title": row.get("best_scope_item_title"),
                    "best_score": row.get("best_score"),
                    "coverage_status": row.get("coverage_status"),
                    "fit_gap_status": row.get("fit_gap_status"),
                    "fit_gap_reason": row.get("fit_gap_reason"),
                    "recommended_action": row.get("recommended_action"),
                    "complexity_signal": row.get("complexity_signal"),
                    "risk_level": row.get("risk_level"),
                    "supporting_scope_items": make_json_safe(
                        row.get("supporting_scope_items") or []
                    ),
                }
            )

        if rows:
            self.client.table("requirement_fit_gap_snapshots").insert(rows).execute()

    def list_fit_gap_snapshots(
        self,
        extraction_session_id: str,
    ) -> list[dict]:
        result = (
            self.client.table("requirement_fit_gap_snapshots")
            .select("*")
            .eq("extraction_session_id", extraction_session_id)
            .order("requirement_code")
            .execute()
        )

        return result.data or []

    def list_extraction_sessions_by_project(
        self,
        project_id: str,
        limit: int = 100,
    ) -> list[dict]:
        result = (
            self.client.table("requirement_extraction_sessions")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        return result.data or []
