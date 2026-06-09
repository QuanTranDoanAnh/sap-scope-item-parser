import pandas as pd
import streamlit as st

from repositories.requirement_repository import RequirementRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.rfp_document_parser import extract_text_from_rfp_upload
from services.requirement_extraction_service import (
    extract_requirements_deterministic,
    LLMRequirementExtractionService,
)
from utils.project_context import require_active_project, show_active_project_banner

st.set_page_config(
    page_title="Requirement Extraction",
    page_icon="📄",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

st.title("📄 Requirement Extraction Workbench")

show_active_project_banner()
project_id = require_active_project()

if "extracted_rfp_text" not in st.session_state:
    st.session_state["extracted_rfp_text"] = ""

if "extracted_requirements_preview" not in st.session_state:
    st.session_state["extracted_requirements_preview"] = []

st.markdown(
    """
    Use this page to extract atomic SAP business process requirements from
    long RFP documents, requirement lists, workshop notes, or pasted text.
    """
)

input_mode = st.radio(
    "Input mode",
    options=["Paste text", "Upload file"],
    horizontal=True,
)

source_file_name = None
source_type = "TEXT"

if input_mode == "Upload file":
    uploaded_file = st.file_uploader(
        "Upload RFP / requirement document",
        type=["txt", "docx", "pdf"],
    )

    if uploaded_file:
        try:
            with st.spinner("Extracting text from uploaded document..."):
                extracted_text = extract_text_from_rfp_upload(uploaded_file)

            st.session_state["extracted_rfp_text"] = extracted_text
            source_file_name = uploaded_file.name
            source_type = uploaded_file.type or "FILE"

            st.success(
                f"Extracted {len(extracted_text)} characters from {uploaded_file.name}."
            )

        except Exception as exc:
            st.error("Failed to extract text from uploaded file.")
            st.exception(exc)

else:
    pasted_text = st.text_area(
        "Paste long RFP / requirement text",
        height=300,
        placeholder="Paste customer business process requirements here...",
    )

    if pasted_text:
        st.session_state["extracted_rfp_text"] = pasted_text
        source_type = "PASTED_TEXT"

raw_text = st.session_state.get("extracted_rfp_text") or ""

if raw_text:
    with st.expander("Preview extracted raw text"):
        st.text_area(
            "Raw text",
            value=raw_text[:10000],
            height=300,
        )

st.divider()

st.subheader("Extraction Settings")

col1, col2, col3 = st.columns(3)

with col1:
    extraction_method = st.selectbox(
        "Extraction method",
        options=["DETERMINISTIC", "LLM_ASSISTED"],
        index=0,
        help=(
            "DETERMINISTIC is fast and free. "
            "LLM_ASSISTED is better for messy paragraph-style RFPs."
        ),
    )

with col2:
    session_name = st.text_input(
        "Extraction session name",
        value="New RFP Requirement Extraction",
    )

with col3:
    created_by = st.text_input(
        "Created by",
        value="",
    )

if st.button("Extract Atomic Requirements", type="primary"):
    if not raw_text.strip():
        st.error("Please paste text or upload a file first.")
        st.stop()

    try:
        if extraction_method == "DETERMINISTIC":
            with st.spinner("Extracting requirements deterministically..."):
                requirements = extract_requirements_deterministic(raw_text)
        else:
            with st.spinner("Extracting requirements with LLM assistance..."):
                extractor = LLMRequirementExtractionService()
                requirements = extractor.extract_requirements(raw_text)

        st.session_state["extracted_requirements_preview"] = [
            req.model_dump() for req in requirements
        ]

        st.success(f"Extracted {len(requirements)} atomic requirements.")

    except Exception as exc:
        st.error("Requirement extraction failed.")
        st.exception(exc)

requirements_preview = st.session_state.get("extracted_requirements_preview") or []

if requirements_preview:
    st.divider()
    st.subheader("Extracted Requirements Preview")

    df = pd.DataFrame(requirements_preview)

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        label="Download Requirements CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="extracted_requirements.csv",
        mime="text/csv",
    )

    st.divider()
    st.subheader("Save Extraction Result")

    if st.button("Save Extracted Requirements to Supabase", type="primary"):
        try:
            repo = RequirementRepository()

            from models.requirement import ExtractedRequirement

            requirements = [ExtractedRequirement(**row) for row in requirements_preview]

            session_id = repo.save_extraction_result(
                session_name=session_name,
                source_file_name=source_file_name,
                source_type=source_type,
                raw_text=raw_text,
                extraction_method=extraction_method,
                requirements=requirements,
                created_by=created_by or None,
                project_id=project_id,
            )

            st.success(
                f"Saved requirement extraction session. Session ID: {session_id}"
            )

        except Exception as exc:
            st.error("Failed to save extracted requirements.")
            st.exception(exc)
else:
    st.info("Extract requirements to preview them here.")
