from typing import Any

from db.supabase_client import get_supabase_client
from models.requirement import ExtractedRequirement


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
    ) -> str:
        payload = {
            "session_name": session_name,
            "source_file_name": source_file_name,
            "source_type": source_type,
            "raw_text": raw_text,
            "extraction_method": extraction_method,
            "created_by": created_by,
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
    ) -> str:
        session_id = self.create_extraction_session(
            session_name=session_name,
            source_file_name=source_file_name,
            source_type=source_type,
            raw_text=raw_text,
            extraction_method=extraction_method,
            created_by=created_by,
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
