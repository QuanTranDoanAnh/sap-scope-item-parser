from pathlib import Path
import fitz  # PyMuPDF


def extract_pdf_text(path: Path) -> str:
    parts: list[str] = []

    with fitz.open(str(path)) as pdf:
        for page in pdf:
            text = page.get_text("text")
            if text:
                parts.append(text)

    return "\n".join(parts)
