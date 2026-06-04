import re
from collections import defaultdict

from models.document import ParsedDocument
from models.scope_item import ScopeItem


SECTION_TITLE_PATTERNS = [
    r"Purpose",
    r"Prerequisites",
    r"Roles",
    r"Master Data",
    r"Process Steps",
    r"Test Procedures",
    r"Procedure",
    r"Configuration",
    r"Set-Up",
]


def extract_title_from_text(text: str) -> str | None:
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    for line in lines[:30]:
        if len(line) > 10 and not line.lower().startswith(
            ("sap", "test script", "customer")
        ):
            if not re.match(r"^\d+$", line):
                return line

    return None


def extract_simple_list_after_keyword(
    text: str, keyword: str, max_items: int = 20
) -> list[str]:
    """
    MVP heuristic extractor.
    Later this should be replaced by layout-aware section parsing + LLM extraction.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    results: list[str] = []

    capture = False
    for line in lines:
        if keyword.lower() in line.lower():
            capture = True
            continue

        if capture:
            if any(
                re.match(pattern, line, re.IGNORECASE)
                for pattern in SECTION_TITLE_PATTERNS
            ):
                break

            if 3 <= len(line) <= 120:
                results.append(line)

            if len(results) >= max_items:
                break

    return deduplicate(results)


def extract_apps(text: str) -> list[str]:
    app_candidates = []

    patterns = [
        r"Manage [A-Za-z0-9 \-/]+",
        r"Create [A-Za-z0-9 \-/]+",
        r"Display [A-Za-z0-9 \-/]+",
        r"Post [A-Za-z0-9 \-/]+",
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text)
        app_candidates.extend(matches)

    return deduplicate([x.strip() for x in app_candidates if len(x.strip()) <= 100])


def deduplicate(values: list[str]) -> list[str]:
    seen = set()
    result = []

    for value in values:
        normalized = value.lower().strip()
        if normalized and normalized not in seen:
            seen.add(normalized)
            result.append(value.strip())

    return result


def build_scope_items(documents: list[ParsedDocument]) -> list[ScopeItem]:
    grouped: dict[str, list[ParsedDocument]] = defaultdict(list)

    for doc in documents:
        if doc.scope_item_id:
            grouped[doc.scope_item_id].append(doc)

    scope_items: list[ScopeItem] = []

    for scope_id, docs in grouped.items():
        combined_text = "\n\n".join(doc.raw_text for doc in docs if doc.raw_text)

        first_doc = docs[0]

        scope_item = ScopeItem(
            scope_item_id=scope_id,
            release_version=first_doc.release_version,
            country=first_doc.country,
            language=first_doc.language,
            documents=docs,
            title=extract_title_from_text(combined_text),
            roles=extract_simple_list_after_keyword(combined_text, "Role"),
            master_data=extract_simple_list_after_keyword(combined_text, "Master Data"),
            process_steps=extract_simple_list_after_keyword(
                combined_text, "Process Step"
            ),
            apps=extract_apps(combined_text),
            setup_activities=extract_simple_list_after_keyword(
                combined_text, "Configuration"
            ),
            confidence="MEDIUM" if len(docs) >= 2 else "LOW",
        )

        scope_items.append(scope_item)

    return sorted(scope_items, key=lambda x: x.scope_item_id)
