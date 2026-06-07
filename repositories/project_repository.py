from typing import Any

from db.supabase_client import get_supabase_client


class ProjectRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def create_project(
        self,
        project_code: str | None,
        project_name: str,
        customer_name: str | None = None,
        opportunity_name: str | None = None,
        country: str | None = None,
        industry: str | None = None,
        solution_area: str | None = None,
        deployment_model: str | None = None,
        description: str | None = None,
        created_by: str | None = None,
    ) -> str:
        result = (
            self.client.table("projects")
            .insert(
                {
                    "project_code": project_code,
                    "project_name": project_name,
                    "customer_name": customer_name,
                    "opportunity_name": opportunity_name,
                    "country": country,
                    "industry": industry,
                    "solution_area": solution_area,
                    "deployment_model": deployment_model,
                    "description": description,
                    "created_by": created_by,
                    "status": "ACTIVE",
                }
            )
            .execute()
        )

        if not result.data:
            raise RuntimeError("Failed to create project.")

        return result.data[0]["id"]

    def list_projects(
        self,
        include_archived: bool = False,
        limit: int = 200,
    ) -> list[dict[str, Any]]:
        query = (
            self.client.table("projects")
            .select("*")
            .order("created_at", desc=True)
            .limit(limit)
        )

        if not include_archived:
            query = query.neq("status", "ARCHIVED")

        result = query.execute()
        return result.data or []

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        result = (
            self.client.table("projects")
            .select("*")
            .eq("id", project_id)
            .single()
            .execute()
        )

        return result.data

    def update_project(
        self,
        project_id: str,
        project_code: str | None,
        project_name: str,
        customer_name: str | None,
        opportunity_name: str | None,
        country: str | None,
        industry: str | None,
        solution_area: str | None,
        deployment_model: str | None,
        status: str,
        description: str | None,
    ) -> None:
        (
            self.client.table("projects")
            .update(
                {
                    "project_code": project_code,
                    "project_name": project_name,
                    "customer_name": customer_name,
                    "opportunity_name": opportunity_name,
                    "country": country,
                    "industry": industry,
                    "solution_area": solution_area,
                    "deployment_model": deployment_model,
                    "status": status,
                    "description": description,
                }
            )
            .eq("id", project_id)
            .execute()
        )

    def archive_project(self, project_id: str) -> None:
        (
            self.client.table("projects")
            .update({"status": "ARCHIVED"})
            .eq("id", project_id)
            .execute()
        )
