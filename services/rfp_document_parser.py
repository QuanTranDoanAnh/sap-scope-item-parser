from pathlib import Path

import fitz
from docx import Document


def extract_text_from_rfp_upload(uploaded_file) -> str:
    suffix = Path(uploaded_file.name).suffix.lower()

    if suffix == ".txt":
        return uploaded_file.getvalue().decode("utf-8", errors="ignore")

    if suffix == ".docx":
        return extract_docx_text(uploaded_file)

    if suffix == ".pdf":
        return extract_pdf_text(uploaded_file)

    raise ValueError(f"Unsupported file type: {suffix}")


def extract_docx_text(uploaded_file) -> str:
    document = Document(uploaded_file)

    parts: list[str] = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    # Extract table content too. Many RFPs store requirements in tables.
    for table in document.tables:
        for row in table.rows:
            cells = []

            for cell in row.cells:
                cell_text = cell.text.strip().replace("\n", " ")
                if cell_text:
                    cells.append(cell_text)

            if cells:
                parts.append(" | ".join(cells))

    return "\n".join(parts)


def extract_pdf_text(uploaded_file) -> str:
    data = uploaded_file.getvalue()
    parts: list[str] = []

    with fitz.open(stream=data, filetype="pdf") as pdf:
        for page_index, page in enumerate(pdf, start=1):
            text = page.get_text("text")

            if text:
                parts.append(f"\n--- Page {page_index} ---\n{text}")

    return "\n".join(parts)
