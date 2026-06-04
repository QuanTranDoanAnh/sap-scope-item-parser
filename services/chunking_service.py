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

        split_chunks = split_text_into_chunks(text)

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

    # Raw document chunks. This is important for fuzzy requirement matching.
    # for doc in item.documents:
    #     if not doc.raw_text:
    #         continue

    #     add_chunk(
    #         chunk_type=f"DOCUMENT_{doc.document_type.value}",
    #         text=doc.raw_text,
    #         source_file_name=doc.file_name,
    #         document_type=doc.document_type.value,
    #     )

    return chunks


def build_chunks_for_scope_items(scope_items: list[ScopeItem]) -> list[ScopeItemChunk]:
    all_chunks: list[ScopeItemChunk] = []

    for item in scope_items:
        all_chunks.extend(build_scope_item_chunks(item))

    return all_chunks
