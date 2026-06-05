import re


def normalize_requirement_document(text: str) -> str:
    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Normalize common bullets.
    text = re.sub(r"[•·▪●◦‣⁃]", "-", text)

    # Normalize whitespace while preserving new lines.
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def create_overlapping_windows(
    text: str,
    max_chars: int = 3500,
    overlap_chars: int = 500,
) -> list[str]:
    text = normalize_requirement_document(text)

    if not text:
        return []

    if len(text) <= max_chars:
        return [text]

    windows: list[str] = []

    start = 0

    while start < len(text):
        end = min(start + max_chars, len(text))
        window = text[start:end]

        if end < len(text):
            boundary_candidates = [
                window.rfind("\n\n"),
                window.rfind("\n- "),
                window.rfind(". "),
                window.rfind("; "),
            ]

            boundary = max(boundary_candidates)

            if boundary > max_chars * 0.55:
                end = start + boundary + 1
                window = text[start:end]

        windows.append(window.strip())

        if end >= len(text):
            break

        start = max(0, end - overlap_chars)

    return windows
