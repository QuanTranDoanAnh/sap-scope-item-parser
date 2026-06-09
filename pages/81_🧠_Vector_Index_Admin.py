import streamlit as st

from repositories.in_memory_repository import init_repository, get_scope_items
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.chunking_service import build_chunks_for_scope_items
from services.vector_indexing_service import VectorIndexingService


st.set_page_config(
    page_title="Vector Index Admin",
    page_icon="🧠",
    layout="wide",
)

init_repository()

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

st.title("🧠 Vector Index Admin")

scope_items = get_scope_items()

if not scope_items:
    st.warning("No local Scope Items found. Please upload and parse a package first.")
    st.stop()

st.subheader("Local Knowledge Base")

col1, col2, col3 = st.columns(3)

chunks_preview = build_chunks_for_scope_items(scope_items)

col1.metric("Scope Items", len(scope_items))
col2.metric("Documents", sum(len(item.documents) for item in scope_items))
col3.metric("Generated Chunks", len(chunks_preview))

st.divider()

st.subheader("Chunk Preview")

with st.expander("Show generated chunks"):
    for chunk in chunks_preview[:20]:
        st.markdown(
            f"**{chunk.scope_item_code} | {chunk.chunk_type} | {chunk.source_file_name or 'entity'}**"
        )
        st.write(chunk.chunk_text[:500])
        st.divider()

st.divider()

st.subheader("Index Chunks into Supabase pgvector")

st.warning(
    "This will delete existing chunks for the local Scope Items and recreate them with embeddings."
)

if st.button("Build / Rebuild Vector Index", type="primary"):
    try:
        with st.spinner("Generating embeddings and saving chunks to Supabase..."):
            service = VectorIndexingService()
            result = service.index_scope_items(scope_items)

        st.success(result["message"])
        st.json(result)

    except Exception as exc:
        st.error("Vector indexing failed.")
        st.exception(exc)
