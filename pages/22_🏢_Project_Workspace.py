import pandas as pd
import streamlit as st

from repositories.project_repository import ProjectRepository
from services.auth_service import (
    login_required,
    show_user_sidebar,
    require_global_role,
    has_global_role_at_least,
    current_username,
)

st.set_page_config(
    page_title="Project Workspace",
    page_icon="🏢",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

show_user_sidebar()
require_global_role("CONSULTANT")

st.title("🏢 Project Workspace")

repo = ProjectRepository()

if "active_project_id" not in st.session_state:
    st.session_state["active_project_id"] = None

tab_select, tab_create, tab_manage = st.tabs(
    ["Select Active Project", "Create Project", "Manage Projects"]
)

with tab_select:
    st.subheader("Select Active Project")

    projects = repo.list_projects(include_archived=False)

    if not projects:
        st.warning("No active projects found. Create a project first.")
    else:
        project_options = {
            f"{p.get('project_code') or ''} | {p.get('project_name')} | {p.get('customer_name') or ''} | {p.get('id')}": p
            for p in projects
        }

        selected_label = st.selectbox(
            "Active project",
            options=list(project_options.keys()),
        )

        selected_project = project_options[selected_label]

        if st.button("Set as Active Project", type="primary"):
            st.session_state["active_project_id"] = selected_project["id"]
            st.success(f"Active project set to: {selected_project.get('project_name')}")

        active_id = st.session_state.get("active_project_id")

        if active_id:
            active_project = repo.get_project(active_id)

            if active_project:
                st.info(
                    f"Current active project: "
                    f"{active_project.get('project_name')} "
                    f"({active_project.get('customer_name') or 'No customer'})"
                )

with tab_create:
    st.subheader("Create New Project")

    col1, col2 = st.columns(2)

    with col1:
        project_code = st.text_input("Project code")
        project_name = st.text_input("Project name")
        customer_name = st.text_input("Customer name")
        opportunity_name = st.text_input("Opportunity name")

    with col2:
        country = st.text_input("Country")
        industry = st.text_input("Industry")
        solution_area = st.selectbox(
            "Solution area",
            options=[
                "",
                "SAP S/4HANA Public Cloud",
                "SAP S/4HANA Private Cloud",
                "SAP BTP",
                "SAP SuccessFactors",
                "SAP CX",
                "Other",
            ],
        )
        deployment_model = st.selectbox(
            "Deployment model",
            options=[
                "",
                "GROW with SAP",
                "RISE with SAP",
                "Private Cloud",
                "Hybrid",
                "Other",
            ],
        )

    description = st.text_area("Description")
    created_by = st.text_input("Created by")

    if st.button("Create Project", type="primary"):
        if not has_global_role_at_least("MANAGER"):
            st.info("Only MANAGER or ADMIN users can create projects.")
        else:
            if not project_name.strip():
                st.error("Project name is required.")
            else:
                try:
                    project_id = repo.create_project(
                        project_code=project_code or None,
                        project_name=project_name,
                        customer_name=customer_name or None,
                        opportunity_name=opportunity_name or None,
                        country=country or None,
                        industry=industry or None,
                        solution_area=solution_area or None,
                        deployment_model=deployment_model or None,
                        description=description or None,
                        created_by=created_by or None,
                    )

                    st.session_state["active_project_id"] = project_id
                    st.success(
                        f"Project created and set as active. Project ID: {project_id}"
                    )
                    st.rerun()

                except Exception as exc:
                    st.error("Failed to create project.")
                    st.exception(exc)

with tab_manage:
    st.subheader("Manage Projects")

    include_archived = st.checkbox("Include archived projects", value=False)
    projects = repo.list_projects(include_archived=include_archived)

    if not projects:
        st.info("No projects found.")
    else:
        project_df = pd.DataFrame(
            [
                {
                    "ID": p.get("id"),
                    "Code": p.get("project_code"),
                    "Project": p.get("project_name"),
                    "Customer": p.get("customer_name"),
                    "Opportunity": p.get("opportunity_name"),
                    "Country": p.get("country"),
                    "Industry": p.get("industry"),
                    "Solution Area": p.get("solution_area"),
                    "Deployment": p.get("deployment_model"),
                    "Status": p.get("status"),
                    "Created By": p.get("created_by"),
                    "Created At": p.get("created_at"),
                }
                for p in projects
            ]
        )

        st.dataframe(
            project_df,
            use_container_width=True,
            hide_index=True,
        )

        project_options = {
            f"{p.get('project_name')} | {p.get('status')} | {p.get('id')}": p
            for p in projects
        }

        selected_manage_label = st.selectbox(
            "Select project to edit",
            options=list(project_options.keys()),
        )

        selected_project = project_options[selected_manage_label]

        st.markdown("### Edit Project")

        edit_col1, edit_col2 = st.columns(2)

        with edit_col1:
            edit_project_code = st.text_input(
                "Project code",
                value=selected_project.get("project_code") or "",
                key="edit_project_code",
            )
            edit_project_name = st.text_input(
                "Project name",
                value=selected_project.get("project_name") or "",
                key="edit_project_name",
            )
            edit_customer_name = st.text_input(
                "Customer name",
                value=selected_project.get("customer_name") or "",
                key="edit_customer_name",
            )
            edit_opportunity_name = st.text_input(
                "Opportunity name",
                value=selected_project.get("opportunity_name") or "",
                key="edit_opportunity_name",
            )

        with edit_col2:
            edit_country = st.text_input(
                "Country",
                value=selected_project.get("country") or "",
                key="edit_country",
            )
            edit_industry = st.text_input(
                "Industry",
                value=selected_project.get("industry") or "",
                key="edit_industry",
            )
            edit_solution_area = st.text_input(
                "Solution area",
                value=selected_project.get("solution_area") or "",
                key="edit_solution_area",
            )
            edit_deployment_model = st.text_input(
                "Deployment model",
                value=selected_project.get("deployment_model") or "",
                key="edit_deployment_model",
            )

        edit_status = st.selectbox(
            "Status",
            options=["ACTIVE", "ON_HOLD", "COMPLETED", "ARCHIVED"],
            index=["ACTIVE", "ON_HOLD", "COMPLETED", "ARCHIVED"].index(
                selected_project.get("status") or "ACTIVE"
            ),
        )

        edit_description = st.text_area(
            "Description",
            value=selected_project.get("description") or "",
            key="edit_description",
        )

        save_col, archive_col = st.columns(2)

        with save_col:
            if st.button("Save Project Changes", type="primary"):
                try:
                    repo.update_project(
                        project_id=selected_project["id"],
                        project_code=edit_project_code or None,
                        project_name=edit_project_name,
                        customer_name=edit_customer_name or None,
                        opportunity_name=edit_opportunity_name or None,
                        country=edit_country or None,
                        industry=edit_industry or None,
                        solution_area=edit_solution_area or None,
                        deployment_model=edit_deployment_model or None,
                        status=edit_status,
                        description=edit_description or None,
                    )
                    st.success("Project updated.")
                    st.rerun()

                except Exception as exc:
                    st.error("Failed to update project.")
                    st.exception(exc)

        with archive_col:
            if selected_project.get("status") != "ARCHIVED":
                if st.button("Archive Project"):
                    repo.archive_project(selected_project["id"])
                    st.success("Project archived.")
                    st.rerun()
