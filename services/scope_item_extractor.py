from collections import defaultdict

from models.document import ParsedDocument, DocumentType
from models.scope_item import ScopeItem
from services.section_extractor import extract_sections
from services.entity_extractor import (
    extract_bullet_like_items,
    extract_fiori_apps,
    extract_scope_item_references,
    detect_accounting_impact,
    detect_integration_signals,
)
from services.title_extractor import extract_scope_item_title


def extract_scope_item_entities(
    docs: list[ParsedDocument], scope_item_id: str | None = None
) -> dict:
    combined_text = "\n\n".join(doc.raw_text for doc in docs if doc.raw_text)

    test_text = "\n\n".join(
        doc.raw_text
        for doc in docs
        if doc.document_type == DocumentType.TEST_SCRIPT and doc.raw_text
    )

    setup_text = "\n\n".join(
        doc.raw_text
        for doc in docs
        if doc.document_type == DocumentType.SETUP_INSTRUCTION and doc.raw_text
    )

    test_sections = extract_sections(test_text)
    setup_sections = extract_sections(setup_text)

    purpose = None
    if "Purpose" in test_sections:
        purpose = test_sections["Purpose"].content[:2000]

    roles = []
    if "Roles" in test_sections:
        roles = extract_bullet_like_items(test_sections["Roles"].content)

    master_data = []
    if "Master Data" in test_sections:
        master_data = extract_bullet_like_items(test_sections["Master Data"].content)

    process_steps = []
    for section_name in [
        "Process Steps",
        "Overview Table",
        "Test Procedures",
        "Procedure",
    ]:
        if section_name in test_sections:
            process_steps.extend(
                extract_bullet_like_items(
                    test_sections[section_name].content, max_items=80
                )
            )

    setup_activities = []
    for section_name in [
        "Configuration",
        "Set-Up",
        "Additional Configuration",
        "Prerequisites",
    ]:
        if section_name in setup_sections:
            setup_activities.extend(
                extract_bullet_like_items(
                    setup_sections[section_name].content, max_items=80
                )
            )

    return {
        "title": extract_scope_item_title(
            test_script_text=test_text,
            setup_text=setup_text,
            combined_text=combined_text,
            scope_item_id=scope_item_id,
        ),
        "purpose": purpose,
        "roles": roles,
        "master_data": master_data,
        "process_steps": process_steps,
        "apps": extract_fiori_apps(combined_text),
        "setup_activities": setup_activities,
        "dependencies": extract_scope_item_references(combined_text),
        "accounting_impact": detect_accounting_impact(combined_text),
        "integration_signals": detect_integration_signals(combined_text),
    }


def calculate_confidence(docs: list[ParsedDocument], entities: dict) -> str:
    has_test_script = any(doc.document_type == DocumentType.TEST_SCRIPT for doc in docs)
    has_setup = any(doc.document_type == DocumentType.SETUP_INSTRUCTION for doc in docs)

    score = 0

    if has_test_script:
        score += 2

    if has_setup:
        score += 2

    if entities.get("title"):
        score += 1

    if entities.get("roles"):
        score += 1

    if entities.get("process_steps"):
        score += 1

    if entities.get("apps"):
        score += 1

    if score >= 6:
        return "HIGH"

    if score >= 3:
        return "MEDIUM"

    return "LOW"


def build_scope_items(documents: list[ParsedDocument]) -> list[ScopeItem]:
    grouped: dict[str, list[ParsedDocument]] = defaultdict(list)

    for doc in documents:
        if doc.scope_item_id:
            grouped[doc.scope_item_id].append(doc)

    scope_items: list[ScopeItem] = []

    for scope_id, docs in grouped.items():
        entities = extract_scope_item_entities(docs, scope_id)

        scope_item = ScopeItem(
            scope_item_id=scope_id,
            release_version=choose_best_metadata_value(docs, "release_version"),
            country=choose_best_metadata_value(docs, "country", ignored_values={"XX"}),
            language=choose_best_metadata_value(docs, "language"),
            documents=docs,
            title=entities["title"],
            purpose=entities["purpose"],
            roles=entities["roles"],
            master_data=entities["master_data"],
            process_steps=entities["process_steps"],
            apps=entities["apps"],
            setup_activities=entities["setup_activities"],
            dependencies=entities["dependencies"],
            integration_signals=entities["integration_signals"],
            accounting_impact=entities["accounting_impact"],
            confidence=calculate_confidence(docs, entities),
        )

        scope_items.append(scope_item)

    return sorted(scope_items, key=lambda x: x.scope_item_id)


def choose_best_metadata_value(
    docs: list[ParsedDocument],
    field_name: str,
    ignored_values: set[str] | None = None,
) -> str | None:
    ignored_values = ignored_values or set()

    for doc in docs:
        value = getattr(doc, field_name, None)

        if value and value not in ignored_values:
            return value

    for doc in docs:
        value = getattr(doc, field_name, None)

        if value:
            return value

    return None
