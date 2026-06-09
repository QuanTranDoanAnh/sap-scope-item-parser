import streamlit as st

from repositories.in_memory_repository import init_repository, get_scope_items
from repositories.local_json_repository import (
    get_kb_file_status,
    clear_local_knowledge_base,
)
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.export_service import (
    scope_items_to_dataframe,
    scope_items_to_json_bytes,
    scope_items_to_excel_bytes,
)


st.set_page_config(
    page_title="Export Knowledge Base",
    page_icon="⬇️",
    layout="wide",
)

init_repository()

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

st.title("⬇️ Export Knowledge Base")

scope_items = get_scope_items()

if not scope_items:
    st.warning("No Scope Items found yet. Please upload and parse a package first.")
    st.stop()

st.subheader("Current Knowledge Base")

col1, col2, col3 = st.columns(3)

col1.metric("Scope Items", len(scope_items))
col2.metric(
    "Documents",
    sum(len(item.documents) for item in scope_items),
)
col3.metric(
    "Extracted Apps",
    sum(len(item.apps) for item in scope_items),
)

status = get_kb_file_status()

with st.expander("Local persistence status"):
    st.json(status)

st.divider()

df = scope_items_to_dataframe(scope_items)

st.subheader("Flat Scope Item Dataset")
st.dataframe(df, width="stretch")

st.divider()

col_json, col_csv, col_excel = st.columns(3)

with col_json:
    st.download_button(
        label="Download JSON",
        data=scope_items_to_json_bytes(scope_items),
        file_name="scope_item_knowledge_base.json",
        mime="application/json",
    )

with col_csv:
    st.download_button(
        label="Download CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="scope_item_knowledge_base.csv",
        mime="text/csv",
    )

with col_excel:
    st.download_button(
        label="Download Excel",
        data=scope_items_to_excel_bytes(scope_items),
        file_name="scope_item_knowledge_base.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

st.divider()

st.subheader("Danger Zone")

with st.expander("Clear local knowledge base"):
    st.warning(
        "This deletes the locally saved JSON knowledge base. It does not delete uploaded source files."
    )

    if st.button("Clear Local Knowledge Base"):
        clear_local_knowledge_base()
        st.success("Local knowledge base cleared. Please restart or refresh the app.")
