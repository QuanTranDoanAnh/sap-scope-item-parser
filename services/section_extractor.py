import re
from dataclasses import dataclass


@dataclass
class ExtractedSection:
    title: str
    content: str
    start_line: int
    end_line: int


KNOWN_SECTION_PATTERNS = [
    "Purpose",
    "Prerequisites",
    "Roles",
    "Master Data",
    "Preliminary Steps",
    "Overview Table",
    "Process Steps",
    "Test Procedures",
    "Procedure",
    "Expected Result",
    "Configuration",
    "Set-Up",
    "Business Conditions",
    "Additional Configuration",
]


def normalize_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def is_section_heading(line: str) -> str | None:
    normalized = normalize_line(line)

    if not normalized:
        return None

    for section in KNOWN_SECTION_PATTERNS:
        if normalized.lower() == section.lower():
            return section

        if normalized.lower().startswith(section.lower() + " "):
            return section

    return None


def extract_sections(text: str) -> dict[str, ExtractedSection]:
    lines = [normalize_line(line) for line in text.splitlines()]
    heading_positions: list[tuple[str, int]] = []

    for index, line in enumerate(lines):
        section_title = is_section_heading(line)
        if section_title:
            heading_positions.append((section_title, index))

    sections: dict[str, ExtractedSection] = {}

    for idx, (title, start_line) in enumerate(heading_positions):
        end_line = (
            heading_positions[idx + 1][1]
            if idx + 1 < len(heading_positions)
            else len(lines)
        )

        content = "\n".join(lines[start_line + 1 : end_line]).strip()

        if content:
            sections[title] = ExtractedSection(
                title=title,
                content=content,
                start_line=start_line,
                end_line=end_line,
            )

    return sections
