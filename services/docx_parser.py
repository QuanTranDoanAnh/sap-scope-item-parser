from pathlib import Path
from docx import Document


def extract_docx_text(path: Path) -> str:
    doc = Document(str(path))

    parts: list[str] = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            row_values = []
            for cell in row.cells:
                cell_text = cell.text.strip().replace("\n", " ")
                row_values.append(cell_text)

            if any(row_values):
                parts.append(" | ".join(row_values))

    return "\n".join(parts)
