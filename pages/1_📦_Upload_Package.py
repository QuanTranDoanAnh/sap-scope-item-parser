from pathlib import Path

import streamlit as st
import pandas as pd

from models.document import ParsedDocument
from repositories.in_memory_repository import (
    init_repository,
    save_documents,
    save_scope_items,
)
from repositories.local_json_repository import (
    save_scope_items_to_json,
    save_documents_to_json,
)
from services.zip_service import save_uploaded_zip, extract_zip
from services.filename_parser import parse_sap_filename
from services.docx_parser import extract_docx_text
from services.pdf_parser import extract_pdf_text
from services.text_cleaning_service import clean_text
from services.scope_item_extractor import build_scope_items


st.set_page_config(page_title="Upload Package", page_icon="📦", layout="wide")

init_repository()

st.title("📦 Upload SAP Best Practices Package")

uploaded_file = st.file_uploader(
    "Upload SAP Best Practices ZIP file",
    type=["zip"],
)

# ✅ Put the checkbox here
save_to_supabase = st.checkbox(
    "Also save parsed results to Supabase",
    value=False,
    help="Enable this only after Supabase configuration is ready.",
)

UPLOAD_DIR = Path("data/uploads")
EXTRACT_DIR = Path("data/extracted")


def parse_document(path: Path) -> ParsedDocument:
    metadata = parse_sap_filename(path.name)

    parsed_doc = ParsedDocument.from_path(path)
    parsed_doc.scope_item_id = metadata["scope_item_id"]
    parsed_doc.release_version = metadata["release_version"]
    parsed_doc.language = metadata["language"]
    parsed_doc.country = metadata["country"]
    parsed_doc.document_type = metadata["document_type"]

    try:
        if path.suffix.lower() == ".docx":
            raw_text = extract_docx_text(path)
        elif path.suffix.lower() == ".pdf":
            raw_text = extract_pdf_text(path)
        else:
            raw_text = ""

        parsed_doc.raw_text = clean_text(raw_text)
        parsed_doc.text_length = len(parsed_doc.raw_text)
        parsed_doc.extraction_status = "SUCCESS"

    except Exception as exc:
        parsed_doc.extraction_status = "FAILED"
        parsed_doc.extraction_error = str(exc)

    return parsed_doc


if uploaded_file:
    if st.button("Parse Package", type="primary"):
        with st.spinner("Saving and extracting package..."):
            zip_path = save_uploaded_zip(uploaded_file, UPLOAD_DIR)
            extracted_files = extract_zip(zip_path, EXTRACT_DIR)

        st.success(f"Extracted {len(extracted_files)} PDF/DOCX files.")

        documents: list[ParsedDocument] = []

        progress = st.progress(0)

        for index, path in enumerate(extracted_files):
            documents.append(parse_document(path))
            progress.progress((index + 1) / len(extracted_files))

        scope_items = build_scope_items(documents)

        save_documents(documents)
        save_scope_items(scope_items)

        save_documents_to_json(documents)
        save_scope_items_to_json(scope_items)

        st.success(
            f"Parsed {len(documents)} documents into {len(scope_items)} Scope Items."
        )

        # ✅ Save to Supabase only if checkbox is enabled
        if save_to_supabase:
            try:
                from repositories.supabase_repository import SupabaseRepository

                with st.spinner("Saving parsed knowledge base to Supabase..."):
                    repo = SupabaseRepository()
                    package_id = repo.save_scope_item_knowledge_base(
                        scope_items=scope_items,
                        package_name=uploaded_file.name,
                        source_file_name=uploaded_file.name,
                    )

                st.success(f"Saved to Supabase. Package ID: {package_id}")

            except Exception as exc:
                st.error("Parsed locally, but failed to save to Supabase.")
                st.exception(exc)

        df = pd.DataFrame(
            [
                {
                    "File Name": doc.file_name,
                    "Scope Item": doc.scope_item_id,
                    "Release": doc.release_version,
                    "Language": doc.language,
                    "Country": doc.country,
                    "Document Type": doc.document_type.value,
                    "Text Length": doc.text_length,
                    "Status": doc.extraction_status,
                    "Error": doc.extraction_error,
                }
                for doc in documents
            ]
        )

        st.dataframe(df, width="stretch")
