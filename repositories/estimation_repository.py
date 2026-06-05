import json
from typing import Any

from db.supabase_client import get_supabase_client


def make_json_safe(value: Any) -> Any:
    try:
        json.dumps(value)
        return value
    except TypeError:
        return json.loads(json.dumps(value, default=str))


class EstimationRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def delete_snapshots_for_session(self, session_id: str) -> None:
        (
            self.client.table("estimation_snapshots")
            .delete()
            .eq("session_id", session_id)
            .execute()
        )

    def save_estimation_snapshots(
        self, session_id: str, estimates: list[dict[str, Any]]
    ) -> None:
        self.delete_snapshots_for_session(session_id)

        rows = []

        for estimate in estimates:
            rows.append(
                {
                    "session_id": session_id,
                    "scope_item_code": estimate.get("scope_item_code"),
                    "title": estimate.get("title"),
                    "review_status": estimate.get("review_status"),
                    "workstream": estimate.get("workstream"),
                    "complexity_class": estimate.get("complexity_class"),
                    "effort_explore": estimate.get("effort_explore"),
                    "effort_realize": estimate.get("effort_realize"),
                    "effort_test": estimate.get("effort_test"),
                    "effort_deploy": estimate.get("effort_deploy"),
                    "effort_total": estimate.get("effort_total"),
                    "estimation_basis": make_json_safe(
                        estimate.get("estimation_basis") or {}
                    ),
                    "assumptions": estimate.get("assumptions"),
                    "exclusions": estimate.get("exclusions"),
                    "consultant_comment": estimate.get("consultant_comment"),
                }
            )

        if rows:
            self.client.table("estimation_snapshots").insert(rows).execute()

    def list_estimation_snapshots(self, session_id: str) -> list[dict[str, Any]]:
        result = (
            self.client.table("estimation_snapshots")
            .select("*")
            .eq("session_id", session_id)
            .order("workstream")
            .execute()
        )

        return result.data or []
