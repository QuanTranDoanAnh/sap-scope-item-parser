import pandas as pd
import streamlit as st

from repositories.project_repository import ProjectRepository
from repositories.user_repository import UserRepository
from services.auth_service import (
    login_required,
    show_user_sidebar,
    require_global_role,
    current_username,
)


st.set_page_config(
    page_title="User Management",
    page_icon="👤",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

st.title("👤 User Management")

user_repo = UserRepository()
project_repo = ProjectRepository()

tab_users, tab_create, tab_password, tab_project_members = st.tabs(
    [
        "Users",
        "Create User",
        "Reset Password",
        "Project Members",
    ]
)

with tab_users:
    st.subheader("Application Users")

    users = user_repo.list_users()

    if users:
        user_df = pd.DataFrame(
            [
                {
                    "Username": u.get("username"),
                    "Email": u.get("email"),
                    "Display Name": u.get("display_name"),
                    "Global Role": u.get("global_role"),
                    "Status": u.get("status"),
                    "Must Change Password": u.get("must_change_password"),
                    "Last Login": u.get("last_login_at"),
                    "Created At": u.get("created_at"),
                }
                for u in users
            ]
        )

        st.dataframe(
            user_df,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No users found.")

    st.markdown("### Edit User")

    user_options = {
        f"{u.get('username')} | {u.get('global_role')} | {u.get('status')}": u
        for u in users
    }

    if user_options:
        selected_user_label = st.selectbox(
            "Select user",
            options=list(user_options.keys()),
        )

        selected_user = user_options[selected_user_label]

        edit_display_name = st.text_input(
            "Display name",
            value=selected_user.get("display_name") or "",
        )

        edit_email = st.text_input(
            "Email",
            value=selected_user.get("email") or "",
        )

        edit_global_role = st.selectbox(
            "Global role",
            options=["ADMIN", "MANAGER", "CONSULTANT", "VIEWER"],
            index=["ADMIN", "MANAGER", "CONSULTANT", "VIEWER"].index(
                selected_user.get("global_role") or "VIEWER"
            ),
        )

        edit_status = st.selectbox(
            "Status",
            options=["ACTIVE", "DISABLED"],
            index=["ACTIVE", "DISABLED"].index(selected_user.get("status") or "ACTIVE"),
        )

        if st.button("Save User Changes", type="primary"):
            try:
                user_repo.update_user_role_status(
                    username=selected_user["username"],
                    display_name=edit_display_name,
                    email=edit_email or None,
                    global_role=edit_global_role,
                    status=edit_status,
                )
                st.success("User updated.")
                st.rerun()

            except Exception as exc:
                st.error("Failed to update user.")
                st.exception(exc)

with tab_create:
    st.subheader("Create User")

    username = st.text_input("Username").strip().lower()
    email = st.text_input("Email").strip().lower()
    display_name = st.text_input("Display name")
    password = st.text_input("Initial password", type="password")

    global_role = st.selectbox(
        "Global role",
        options=["ADMIN", "MANAGER", "CONSULTANT", "VIEWER"],
        index=3,
    )

    must_change_password = st.checkbox(
        "Must change password",
        value=True,
        help="For MVP this is stored only. Password-change workflow can be added next.",
    )

    if st.button("Create User", type="primary"):
        if not username or not password:
            st.error("Username and password are required.")
        else:
            try:
                user_id = user_repo.create_user(
                    username=username,
                    password=password,
                    email=email or None,
                    display_name=display_name or username,
                    global_role=global_role,
                    status="ACTIVE",
                    created_by=current_username(),
                    must_change_password=must_change_password,
                )

                st.success(f"User created. ID: {user_id}")
                st.rerun()

            except Exception as exc:
                st.error("Failed to create user.")
                st.exception(exc)

with tab_password:
    st.subheader("Reset Password")

    users = user_repo.list_users()

    user_options = {
        f"{u.get('username')} | {u.get('display_name') or ''}": u for u in users
    }

    if not user_options:
        st.info("No users available.")
    else:
        selected_label = st.selectbox(
            "Select user",
            options=list(user_options.keys()),
            key="reset_user_select",
        )

        selected_user = user_options[selected_label]

        new_password = st.text_input(
            "New password",
            type="password",
            key="new_password",
        )

        must_change = st.checkbox(
            "Must change password after reset",
            value=True,
        )

        if st.button("Reset Password", type="primary"):
            if not new_password:
                st.error("New password is required.")
            else:
                try:
                    user_repo.reset_password(
                        username=selected_user["username"],
                        new_password=new_password,
                        must_change_password=must_change,
                    )
                    st.success("Password reset.")
                except Exception as exc:
                    st.error("Failed to reset password.")
                    st.exception(exc)

with tab_project_members:
    st.subheader("Project Membership")

    projects = project_repo.list_projects(include_archived=False)
    users = user_repo.list_users()

    if not projects:
        st.warning("No active projects found.")
    elif not users:
        st.warning("No users found.")
    else:
        project_options = {
            f"{p.get('project_name')} | {p.get('customer_name') or ''} | {p.get('id')}": p
            for p in projects
        }

        selected_project_label = st.selectbox(
            "Select project",
            options=list(project_options.keys()),
        )

        selected_project = project_options[selected_project_label]
        project_id = selected_project["id"]

        members = user_repo.list_project_members(project_id)

        st.markdown("### Current Members")

        if members:
            st.dataframe(
                pd.DataFrame(members),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No members assigned.")

        st.markdown("### Add or Update Member")

        user_options = {
            f"{u.get('username')} | {u.get('display_name') or ''} | {u.get('global_role')}": u
            for u in users
            if u.get("status") == "ACTIVE"
        }

        selected_member_label = st.selectbox(
            "User",
            options=list(user_options.keys()),
        )

        selected_member = user_options[selected_member_label]

        project_role = st.selectbox(
            "Project role",
            options=[
                "PROJECT_OWNER",
                "PROJECT_MANAGER",
                "PROJECT_CONSULTANT",
                "PROJECT_VIEWER",
            ],
            index=3,
        )

        if st.button("Save Project Member", type="primary"):
            try:
                user_repo.add_project_member(
                    project_id=project_id,
                    username=selected_member["username"],
                    project_role=project_role,
                )
                st.success("Project member saved.")
                st.rerun()

            except Exception as exc:
                st.error("Failed to save project member.")
                st.exception(exc)

        st.markdown("### Remove Member")

        member_options = {
            f"{m.get('username')} | {m.get('project_role')}": m for m in members
        }

        if member_options:
            selected_remove_label = st.selectbox(
                "Member to remove",
                options=list(member_options.keys()),
            )

            selected_remove = member_options[selected_remove_label]

            if st.button("Remove Member"):
                try:
                    user_repo.remove_project_member(
                        project_id=project_id,
                        username=selected_remove["username"],
                    )
                    st.success("Project member removed.")
                    st.rerun()

                except Exception as exc:
                    st.error("Failed to remove member.")
                    st.exception(exc)
