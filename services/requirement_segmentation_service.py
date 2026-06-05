import re
from dataclasses import dataclass


@dataclass
class RequirementSegment:
    segment_id: str
    title: str
    text: str
    source: str = "MANUAL"


def clean_requirement_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_requirement_text(
    text: str,
    max_chars: int = 2500,
    min_chars: int = 150,
) -> list[RequirementSegment]:
    """
    Improved MVP segmentation.

    If the text is long, always split it into paragraph windows.
    This prevents a long pasted RFP from being treated as one segment.
    """

    text = clean_requirement_text(text)

    if not text:
        return []

    # Important fix:
    # If the text is long, force paragraph/window splitting first.
    if len(text) > max_chars:
        sections = split_by_paragraph_windows(text, max_chars=max_chars)
    else:
        sections = split_by_headings(text)

        if len(sections) <= 1:
            sections = split_by_paragraph_windows(text, max_chars=max_chars)

    segments = []

    for index, section in enumerate(sections, start=1):
        section = section.strip()

        if len(section) < min_chars:
            continue

        title = infer_segment_title(section, index)

        segments.append(
            RequirementSegment(
                segment_id=f"REQ-{index:03d}",
                title=title,
                text=section,
            )
        )

    return segments


def split_by_headings(text: str) -> list[str]:
    lines = text.splitlines()

    sections = []
    current = []

    heading_pattern = re.compile(
        r"^(\d+(\.\d+)*[\)\.]?\s+|[A-Z][A-Z\s/&-]{5,}$|Requirement\s+\d+|Process\s+\d+)",
        re.IGNORECASE,
    )

    for line in lines:
        stripped = line.strip()

        if heading_pattern.match(stripped) and current:
            sections.append("\n".join(current))
            current = [stripped]
        else:
            current.append(stripped)

    if current:
        sections.append("\n".join(current))

    return sections


def split_by_paragraph_windows(text: str, max_chars: int = 2500) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    # If the document is one huge paragraph, split by sentence windows.
    if len(paragraphs) <= 1:
        return split_by_sentence_windows(text, max_chars=max_chars)

    chunks = []
    current = ""

    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            if current:
                chunks.append(current)
                current = ""

            chunks.extend(split_by_sentence_windows(paragraph, max_chars=max_chars))
            continue

        if len(current) + len(paragraph) + 2 <= max_chars:
            current = f"{current}\n\n{paragraph}".strip()
        else:
            if current:
                chunks.append(current)
            current = paragraph

    if current:
        chunks.append(current)

    return chunks


def split_by_sentence_windows(text: str, max_chars: int = 2500) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()

        if not sentence:
            continue

        if len(current) + len(sentence) + 1 <= max_chars:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)

            # If a single sentence is still too long, hard-split it.
            if len(sentence) > max_chars:
                for start in range(0, len(sentence), max_chars):
                    chunks.append(sentence[start : start + max_chars])
                current = ""
            else:
                current = sentence

    if current:
        chunks.append(current)

    return chunks


def infer_segment_title(text: str, index: int) -> str:
    first_line = next(
        (line.strip() for line in text.splitlines() if line.strip()),
        "",
    )

    if first_line and len(first_line) <= 120:
        return first_line

    return f"Requirement Segment {index}"
