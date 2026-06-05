from pathlib import Path
import fitz
from docx import Document


def extract_text_from_uploaded_requirement(file) -> str:
    suffix = Path(file.name).suffix.lower()

    if suffix == ".txt":
        return file.getvalue().decode("utf-8", errors="ignore")

    if suffix == ".docx":
        return extract_docx_requirement_text(file)

    if suffix == ".pdf":
        return extract_pdf_requirement_text(file)

    raise ValueError(f"Unsupported requirement file type: {suffix}")


def extract_docx_requirement_text(file) -> str:
    doc = Document(file)

    parts = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            values = []
            for cell in row.cells:
                cell_text = cell.text.strip().replace("\n", " ")
                values.append(cell_text)

            if any(values):
                parts.append(" | ".join(values))

    return "\n".join(parts)


def extract_pdf_requirement_text(file) -> str:
    data = file.getvalue()
    parts = []

    with fitz.open(stream=data, filetype="pdf") as pdf:
        for page in pdf:
            text = page.get_text("text")
            if text:
                parts.append(text)

    return "\n".join(parts)
