from models.scope_item import ScopeItem
from models.chunk import ScopeItemChunk


MAX_CHARS = 1800
OVERLAP_CHARS = 200


def split_text_into_chunks(
    text: str,
    max_chars: int = MAX_CHARS,
    overlap_chars: int = OVERLAP_CHARS,
) -> list[str]:
    text = text.strip()

    if not text:
        return []

    if len(text) <= max_chars:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = start + max_chars

        # Prefer cutting at paragraph or sentence boundary
        window = text[start:end]
        cut = max(
            window.rfind("\n\n"),
            window.rfind(". "),
            window.rfind("\n"),
        )

        if cut > 500:
            end = start + cut + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = max(end - overlap_chars, end)

    return chunks


def build_entity_chunk_text(label: str, values: list[str]) -> str:
    if not values:
        return ""

    return f"{label}:\n" + "\n".join(f"- {value}" for value in values)


def build_scope_item_chunks(item: ScopeItem) -> list[ScopeItemChunk]:
    chunks: list[ScopeItemChunk] = []

    def add_chunk(
        chunk_type: str,
        text: str,
        source_file_name: str | None = None,
        document_type: str | None = None,
    ):
        if not text or not text.strip():
            return

        # Add scope metadata into every chunk.
        enriched_text = (
            f"Scope Item ID: {item.scope_item_id}\n"
            f"Title: {item.title or ''}\n"
            f"Country: {item.country or ''}\n"
            f"Release: {item.release_version or ''}\n\n"
            f"{text}"
        )

        split_chunks = split_text_into_chunks(enriched_text)

        for idx, chunk_text in enumerate(split_chunks):
            chunks.append(
                ScopeItemChunk(
                    scope_item_code=item.scope_item_id,
                    title=item.title,
                    country=item.country or "",
                    release_version=item.release_version or "",
                    chunk_type=chunk_type,
                    chunk_text=chunk_text,
                    chunk_index=len(chunks),
                    source_file_name=source_file_name,
                    document_type=document_type,
                    metadata={
                        "local_chunk_index": idx,
                    },
                )
            )

    add_chunk(
        "SCOPE_SUMMARY",
        build_scope_summary_text(item),
    )

    if item.purpose:
        add_chunk("PURPOSE", item.purpose)

    add_chunk("ROLES", build_entity_chunk_text("Business roles", item.roles))
    add_chunk("MASTER_DATA", build_entity_chunk_text("Master data", item.master_data))
    add_chunk(
        "PROCESS_STEPS", build_entity_chunk_text("Process steps", item.process_steps)
    )
    add_chunk("APPS", build_entity_chunk_text("SAP apps and transactions", item.apps))
    add_chunk(
        "SETUP_ACTIVITIES",
        build_entity_chunk_text("Setup activities", item.setup_activities),
    )
    add_chunk(
        "DEPENDENCIES", build_entity_chunk_text("Dependencies", item.dependencies)
    )
    add_chunk(
        "INTEGRATION_SIGNALS",
        build_entity_chunk_text("Integration signals", item.integration_signals),
    )

    return chunks


def build_chunks_for_scope_items(scope_items: list[ScopeItem]) -> list[ScopeItemChunk]:
    all_chunks: list[ScopeItemChunk] = []

    for item in scope_items:
        all_chunks.extend(build_scope_item_chunks(item))

    return all_chunks


def build_scope_summary_text(item: ScopeItem) -> str:
    lines = [
        f"Scope Item ID: {item.scope_item_id}",
        f"Title: {item.title or ''}",
        f"Country: {item.country or ''}",
        f"Release: {item.release_version or ''}",
        "",
        "Purpose:",
        item.purpose or "",
        "",
        "Business Roles:",
        "\n".join(f"- {role}" for role in item.roles[:20]),
        "",
        "Master Data:",
        "\n".join(f"- {md}" for md in item.master_data[:30]),
        "",
        "Process Steps:",
        "\n".join(f"- {step}" for step in item.process_steps[:40]),
        "",
        "SAP Apps / Transactions:",
        "\n".join(f"- {app}" for app in item.apps[:30]),
        "",
        "Setup Activities:",
        "\n".join(f"- {activity}" for activity in item.setup_activities[:30]),
        "",
        "Integration Signals:",
        "\n".join(f"- {signal}" for signal in item.integration_signals[:20]),
        "",
        f"Accounting Impact: {'Yes' if item.accounting_impact else 'No'}",
    ]

    return "\n".join(lines).strip()


def calculate_rule_boost(requirement_text: str, candidate: dict) -> float:
    requirement = requirement_text.lower()
    title = (candidate.get("Title") or "").lower()
    evidence = (candidate.get("Best Evidence") or "").lower()
    combined = title + " " + evidence

    boost = 0.0

    intercompany_terms = [
        "intercompany",
        "affiliate",
        "company code",
        "another company",
        "different country",
        "supplying company",
        "ordering company",
    ]

    billing_terms = [
        "customer invoice",
        "intercompany invoice",
        "billing",
        "ap accounting",
        "accounts payable",
        "journal entry",
    ]

    logistics_terms = [
        "sales order",
        "delivery",
        "goods issue",
        "ship",
        "shipping",
        "outbound delivery",
    ]

    if (
        any(term in requirement for term in intercompany_terms)
        and "intercompany" in combined
    ):
        boost += 0.12

    if any(term in requirement for term in billing_terms) and any(
        term in combined for term in billing_terms
    ):
        boost += 0.08

    if any(term in requirement for term in logistics_terms) and any(
        term in combined for term in logistics_terms
    ):
        boost += 0.05

    return min(boost, 0.20)
