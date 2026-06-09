import streamlit as st

from services.auth_service import require_global_role

st.set_page_config(page_title="Graph Explorer", page_icon="🕸️", layout="wide")

require_global_role("CONSULTANT")

st.title("🕸️ Graph Explorer")

st.info(
    """
    This page will be implemented in the next phase.

    Planned capabilities:
    - Push extracted Scope Items to Neo4j
    - Visualize Scope Item relationships
    - Show dependencies between Scope Items
    - Explore relationships among roles, apps, master data, process steps, and configuration activities
    - Support GraphRAG retrieval
    """
)
