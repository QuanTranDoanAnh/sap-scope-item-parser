from typing import Any

from db.supabase_client import get_supabase_client
from utils.password_utils import hash_password
from utils.time_utils import utc_now_iso


class UserRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def create_user(
        self,
        username: str,
        password: str,
        email: str | None,
        display_name: str,
        global_role: str = "VIEWER",
        status: str = "ACTIVE",
        created_by: str | None = None,
        must_change_password: bool = False,
    ) -> str:
        username = username.strip().lower()

        if not username:
            raise ValueError("Username is required.")

        if not password:
            raise ValueError("Password is required.")

        payload = {
            "username": username,
            "email": email.strip().lower() if email else None,
            "display_name": display_name,
            "password_hash": hash_password(password),
            "global_role": global_role,
            "status": status,
            "created_by": created_by,
            "must_change_password": must_change_password,
        }

        result = self.client.table("app_users").insert(payload).execute()

        if not result.data:
            raise RuntimeError("Failed to create user.")

        return result.data[0]["id"]

    def list_users(self) -> list[dict[str, Any]]:
        result = (
            self.client.table("app_users")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return result.data or []

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        username = username.strip().lower()

        result = (
            self.client.table("app_users")
            .select("*")
            .eq("username", username)
            .limit(1)
            .execute()
        )

        rows = result.data or []
        return rows[0] if rows else None

    def update_user_role_status(
        self,
        username: str,
        display_name: str,
        email: str | None,
        global_role: str,
        status: str,
    ) -> None:
        username = username.strip().lower()

        (
            self.client.table("app_users")
            .update(
                {
                    "display_name": display_name,
                    "email": email.strip().lower() if email else None,
                    "global_role": global_role,
                    "status": status,
                    "updated_at": utc_now_iso(),
                }
            )
            .eq("username", username)
            .execute()
        )

    def reset_password(
        self,
        username: str,
        new_password: str,
        must_change_password: bool = True,
    ) -> None:
        username = username.strip().lower()

        (
            self.client.table("app_users")
            .update(
                {
                    "password_hash": hash_password(new_password),
                    "must_change_password": must_change_password,
                    "updated_at": utc_now_iso(),
                }
            )
            .eq("username", username)
            .execute()
        )

    def update_last_login(self, username: str) -> None:
        username = username.strip().lower()

        (
            self.client.table("app_users")
            .update(
                {
                    "last_login_at": utc_now_iso(),
                    "updated_at": utc_now_iso(),
                }
            )
            .eq("username", username)
            .execute()
        )

    def build_authenticator_credentials(self) -> dict[str, Any]:
        users = self.list_users()

        credentials = {"usernames": {}}

        for user in users:
            if user.get("status") != "ACTIVE":
                continue

            username = user.get("username")

            if not username:
                continue

            credentials["usernames"][username] = {
                "email": user.get("email") or "",
                "name": user.get("display_name") or username,
                "password": user.get("password_hash"),
            }

        return credentials

    def add_project_member(
        self,
        project_id: str,
        username: str,
        project_role: str,
    ) -> None:
        username = username.strip().lower()

        existing = (
            self.client.table("project_members")
            .select("id")
            .eq("project_id", project_id)
            .eq("username", username)
            .limit(1)
            .execute()
        )

        rows = existing.data or []

        payload = {
            "project_id": project_id,
            "username": username,
            "project_role": project_role,
        }

        if rows:
            (
                self.client.table("project_members")
                .update({"project_role": project_role})
                .eq("id", rows[0]["id"])
                .execute()
            )
        else:
            self.client.table("project_members").insert(payload).execute()

    def remove_project_member(
        self,
        project_id: str,
        username: str,
    ) -> None:
        username = username.strip().lower()

        (
            self.client.table("project_members")
            .delete()
            .eq("project_id", project_id)
            .eq("username", username)
            .execute()
        )

    def list_project_members(
        self,
        project_id: str,
    ) -> list[dict[str, Any]]:
        result = (
            self.client.table("project_members")
            .select("*")
            .eq("project_id", project_id)
            .order("created_at", desc=True)
            .execute()
        )

        return result.data or []

    def get_project_role(
        self,
        project_id: str,
        username: str,
    ) -> str | None:
        username = username.strip().lower()

        result = (
            self.client.table("project_members")
            .select("project_role")
            .eq("project_id", project_id)
            .eq("username", username)
            .limit(1)
            .execute()
        )

        rows = result.data or []

        if not rows:
            return None

        return rows[0].get("project_role")
