import json
from typing import Any

from db.supabase_client import get_supabase_client
from utils.time_utils import utc_now_iso


def make_json_safe(value: Any) -> Any:
    try:
        json.dumps(value)
        return value
    except TypeError:
        return json.loads(json.dumps(value, default=str))


class BackgroundJobRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def create_job(
        self,
        job_type: str,
        input_payload: dict[str, Any],
        created_by: str | None = None,
        project_id: str | None = None,
    ) -> str:
        result = (
            self.client.table("background_jobs")
            .insert(
                {
                    "job_type": job_type,
                    "status": "PENDING",
                    "progress_percent": 0,
                    "current_step": "Job created",
                    "input_payload": make_json_safe(input_payload),
                    "created_by": created_by,
                    "created_at": utc_now_iso(),
                    "project_id": project_id,
                }
            )
            .execute()
        )

        if not result.data:
            raise RuntimeError("Failed to create background job.")

        return result.data[0]["id"]

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        result = (
            self.client.table("background_jobs")
            .select("*")
            .eq("id", job_id)
            .single()
            .execute()
        )

        return result.data

    def list_jobs(self, limit: int = 100) -> list[dict[str, Any]]:
        result = (
            self.client.table("background_jobs")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        return result.data or []

    def mark_running(self, job_id: str, current_step: str = "Running") -> None:
        (
            self.client.table("background_jobs")
            .update(
                {
                    "status": "RUNNING",
                    "progress_percent": 1,
                    "current_step": current_step,
                    "started_at": utc_now_iso(),
                }
            )
            .eq("id", job_id)
            .execute()
        )

    def update_progress(
        self,
        job_id: str,
        progress_percent: int,
        current_step: str,
        log_message: str | None = None,
    ) -> None:
        job = self.get_job(job_id)

        logs = job.get("logs") if job else []
        logs = logs or []

        if log_message:
            logs.append(
                {
                    "progress_percent": progress_percent,
                    "message": log_message,
                }
            )

        (
            self.client.table("background_jobs")
            .update(
                {
                    "progress_percent": max(0, min(progress_percent, 100)),
                    "current_step": current_step,
                    "logs": make_json_safe(logs),
                    "updated_at": utc_now_iso(),
                }
            )
            .eq("id", job_id)
            .execute()
        )

    def mark_completed(
        self,
        job_id: str,
        output_payload: dict[str, Any] | None = None,
        current_step: str = "Completed",
    ) -> None:
        (
            self.client.table("background_jobs")
            .update(
                {
                    "status": "COMPLETED",
                    "progress_percent": 100,
                    "current_step": current_step,
                    "output_payload": make_json_safe(output_payload or {}),
                    "completed_at": utc_now_iso(),
                    "updated_at": utc_now_iso(),
                }
            )
            .eq("id", job_id)
            .execute()
        )

    def mark_failed(
        self,
        job_id: str,
        error_message: str,
        current_step: str = "Failed",
    ) -> None:
        (
            self.client.table("background_jobs")
            .update(
                {
                    "status": "FAILED",
                    "current_step": current_step,
                    "error_message": error_message,
                    "completed_at": utc_now_iso(),
                    "updated_at": utc_now_iso(),
                }
            )
            .eq("id", job_id)
            .execute()
        )

    def cancel_job(self, job_id: str) -> None:
        (
            self.client.table("background_jobs")
            .update(
                {
                    "status": "CANCELLED",
                    "current_step": "Cancelled by user",
                    "completed_at": utc_now_iso(),
                    "updated_at": utc_now_iso(),
                }
            )
            .eq("id", job_id)
            .execute()
        )

    def list_jobs_by_project(
        self,
        project_id: str,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        result = (
            self.client.table("background_jobs")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )

        return result.data or []
