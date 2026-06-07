import streamlit as st
from services.auth_service import login_required, show_user_sidebar

st.set_page_config(
    page_title="SAP Scope Item Parser",
    page_icon="📘",
    layout="wide",
)

current_user = login_required()
show_user_sidebar()

st.title("📘 SAP Scope Item Parser")
st.caption("Streamlit MVP for parsing SAP Best Practices Scope Item documents")

st.markdown(
    """
    This MVP helps SAP presales and solution consultants parse SAP Best Practices
    packages and build a searchable Scope Item Library.

    ### MVP capabilities

    1. Upload SAP Best Practices ZIP package
    2. Extract PDF and DOCX documents
    3. Detect Scope Item ID, release, language, and country
    4. Classify documents as Test Script or Set-Up Instruction
    5. Build an initial Scope Item Library
    6. Prepare the foundation for GraphRAG and estimation
    """
)

st.info("Start from the left menu: 📦 Upload Package → 📚 Scope Item Library.")
