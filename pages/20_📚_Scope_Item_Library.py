import streamlit as st
import pandas as pd

from repositories.in_memory_repository import init_repository, get_scope_items
from services.auth_service import login_required, require_global_role, show_user_sidebar


st.set_page_config(page_title="Scope Item Library", page_icon="📚", layout="wide")

init_repository()

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()

st.title("📚 Scope Item Library")

scope_items = get_scope_items()

if not scope_items:
    st.warning("No Scope Items found yet. Please upload and parse a package first.")
    st.stop()

df = pd.DataFrame(
    [
        {
            "Scope Item ID": item.scope_item_id,
            "Title": item.title,
            "Release": item.release_version,
            "Country": item.country,
            "Language": item.language,
            "Documents": len(item.documents),
            "Roles": len(item.roles),
            "Master Data": len(item.master_data),
            "Process Steps": len(item.process_steps),
            "Apps": len(item.apps),
            "Confidence": item.confidence,
            "Dependencies": len(item.dependencies),
            "Integration Signals": len(item.integration_signals),
            "Accounting Impact": item.accounting_impact,
        }
        for item in scope_items
    ]
)

st.dataframe(df, width="stretch")

st.divider()

selected_scope_id = st.selectbox(
    "Select Scope Item",
    options=[item.scope_item_id for item in scope_items],
)

selected_item = next(
    item for item in scope_items if item.scope_item_id == selected_scope_id
)

st.subheader(f"{selected_item.scope_item_id} - {selected_item.title or 'Untitled'}")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Documents", len(selected_item.documents))
col2.metric("Roles", len(selected_item.roles))
col3.metric("Process Steps", len(selected_item.process_steps))
col4.metric("Apps", len(selected_item.apps))

tab_overview, tab_documents, tab_entities, tab_raw = st.tabs(
    ["Overview", "Documents", "Extracted Entities", "Raw Text Preview"]
)

with tab_overview:
    st.write("**Release:**", selected_item.release_version)
    st.write("**Country:**", selected_item.country)
    st.write("**Language:**", selected_item.language)
    st.write("**Confidence:**", selected_item.confidence)

with tab_documents:
    for doc in selected_item.documents:
        with st.expander(f"{doc.document_type.value} - {doc.file_name}"):
            st.write("File path:", doc.file_path)
            st.write("Text length:", doc.text_length)
            st.write("Status:", doc.extraction_status)
            if doc.extraction_error:
                st.error(doc.extraction_error)

with tab_entities:
    st.markdown("### Roles")
    st.write(selected_item.roles or "No roles extracted yet.")

    st.markdown("### Master Data")
    st.write(selected_item.master_data or "No master data extracted yet.")

    st.markdown("### Process Steps")
    st.write(selected_item.process_steps or "No process steps extracted yet.")

    st.markdown("### Apps")
    st.write(selected_item.apps or "No apps extracted yet.")

    st.markdown("### Setup Activities")
    st.write(selected_item.setup_activities or "No setup activities extracted yet.")

    st.markdown("### Dependencies")
    st.write(selected_item.dependencies or "No dependencies extracted yet.")

    st.markdown("### Integration Signals")
    st.write(
        selected_item.integration_signals or "No integration signals extracted yet."
    )

    st.markdown("### Accounting Impact")
    st.write("Yes" if selected_item.accounting_impact else "No")

with tab_raw:
    for doc in selected_item.documents:
        with st.expander(doc.file_name):
            preview = doc.raw_text[:5000]
            st.text_area(
                label=f"Preview - {doc.file_name}",
                value=preview,
                height=400,
            )
