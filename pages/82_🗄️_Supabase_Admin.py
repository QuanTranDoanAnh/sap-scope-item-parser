import streamlit as st
import pandas as pd

from repositories.in_memory_repository import init_repository, get_scope_items
from repositories.supabase_repository import SupabaseRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar


st.set_page_config(
    page_title="Supabase Admin",
    page_icon="🗄️",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

init_repository()

st.title("🗄️ Supabase Admin")

scope_items = get_scope_items()

st.subheader("Local Knowledge Base Status")

col1, col2, col3 = st.columns(3)

col1.metric("Local Scope Items", len(scope_items))
col2.metric(
    "Local Documents",
    sum(len(item.documents) for item in scope_items),
)
col3.metric(
    "Local Process Steps",
    sum(len(item.process_steps) for item in scope_items),
)

st.divider()

st.subheader("Push Local Knowledge Base to Supabase")

package_name = st.text_input(
    "Package name",
    value="SAP_Best_Practices_Local_Import",
)

source_file_name = st.text_input(
    "Source file name",
    value="",
)

if not scope_items:
    st.warning("No local Scope Items found. Please upload and parse a package first.")
else:
    include_raw_text = st.checkbox(
        "Include full raw text in Supabase documents table",
        value=False,
        help="For large packages, keep this unchecked. Raw text makes saving much slower.",
    )

    if st.button("Save to Supabase in Bulk", type="primary"):
        try:
            repo = SupabaseRepository()

            with st.spinner("Bulk saving knowledge base to Supabase..."):
                package_id = repo.save_scope_item_knowledge_base_bulk(
                    scope_items=scope_items,
                    package_name=package_name,
                    source_file_name=source_file_name or None,
                    include_raw_text=include_raw_text,
                )

            st.success(
                f"Bulk saved knowledge base to Supabase. Package ID: {package_id}"
            )

        except Exception as exc:
            st.error("Failed to bulk save to Supabase.")
            st.exception(exc)

st.divider()

st.subheader("Supabase Data Preview")

if st.button("Refresh Supabase Data"):
    try:
        repo = SupabaseRepository()

        packages = repo.fetch_package_summary()
        db_scope_items = repo.fetch_scope_items_summary()

        tab_packages, tab_scope_items = st.tabs(["Uploaded Packages", "Scope Items"])

        with tab_packages:
            if packages:
                st.dataframe(pd.DataFrame(packages), use_container_width=True)
            else:
                st.info("No packages found in Supabase.")

        with tab_scope_items:
            if db_scope_items:
                st.dataframe(pd.DataFrame(db_scope_items), use_container_width=True)
            else:
                st.info("No scope items found in Supabase.")

    except Exception as exc:
        st.error("Failed to read from Supabase.")
        st.exception(exc)
