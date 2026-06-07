import json
from pathlib import Path
from typing import Any

from models.scope_item import ScopeItem
from models.document import ParsedDocument


KB_DIR = Path("data/knowledge_base")
SCOPE_ITEMS_FILE = KB_DIR / "scope_items.json"
DOCUMENTS_FILE = KB_DIR / "documents.json"


def ensure_kb_dir() -> None:
    KB_DIR.mkdir(parents=True, exist_ok=True)


def save_scope_items_to_json(scope_items: list[ScopeItem]) -> None:
    ensure_kb_dir()

    payload = [item.model_dump(mode="json") for item in scope_items]

    with open(SCOPE_ITEMS_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def load_scope_items_from_json() -> list[ScopeItem]:
    if not SCOPE_ITEMS_FILE.exists():
        return []

    with open(SCOPE_ITEMS_FILE, "r", encoding="utf-8") as f:
        payload = json.load(f)

    return [ScopeItem.model_validate(item) for item in payload]


def save_documents_to_json(documents: list[ParsedDocument]) -> None:
    ensure_kb_dir()

    payload = [
        doc.model_dump(mode="json", exclude={"source_bytes"}) for doc in documents
    ]

    with open(DOCUMENTS_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def load_documents_from_json() -> list[ParsedDocument]:
    if not DOCUMENTS_FILE.exists():
        return []

    with open(DOCUMENTS_FILE, "r", encoding="utf-8") as f:
        payload = json.load(f)

    return [ParsedDocument.model_validate(doc) for doc in payload]


def clear_local_knowledge_base() -> None:
    if SCOPE_ITEMS_FILE.exists():
        SCOPE_ITEMS_FILE.unlink()

    if DOCUMENTS_FILE.exists():
        DOCUMENTS_FILE.unlink()


def get_kb_file_status() -> dict[str, Any]:
    return {
        "scope_items_file_exists": SCOPE_ITEMS_FILE.exists(),
        "documents_file_exists": DOCUMENTS_FILE.exists(),
        "scope_items_file": str(SCOPE_ITEMS_FILE),
        "documents_file": str(DOCUMENTS_FILE),
    }
