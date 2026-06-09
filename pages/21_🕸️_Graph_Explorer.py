import streamlit as st

from services.auth_service import login_required, require_global_role, show_user_sidebar

st.set_page_config(page_title="Graph Explorer", page_icon="🕸️", layout="wide")

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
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
