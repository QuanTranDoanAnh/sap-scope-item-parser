import streamlit as st

from repositories.project_repository import ProjectRepository


def get_active_project_id() -> str | None:
    return st.session_state.get("active_project_id")


def get_active_project() -> dict | None:
    project_id = get_active_project_id()

    if not project_id:
        return None

    repo = ProjectRepository()
    return repo.get_project(project_id)


def require_active_project() -> str:
    project_id = get_active_project_id()

    if not project_id:
        st.warning(
            "No active project selected. Please open Project Workspace and select or create a project first."
        )
        st.stop()

    return project_id


def show_active_project_banner() -> None:
    project = get_active_project()

    if not project:
        st.warning("No active project selected.")
        return

    st.info(
        f"Active Project: {project.get('project_name')} "
        f"| Customer: {project.get('customer_name') or '-'} "
        f"| Status: {project.get('status')}"
    )
