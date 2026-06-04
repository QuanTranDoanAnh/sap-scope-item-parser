import re


NOISE_LINES = {
    "PUBLIC",
    "PRIVATE",
    "CONFIDENTIAL",
    "Test Script",
    "Table of Contents",
    "Content",
}


def normalize_title(title: str) -> str:
    title = re.sub(r"\s+", " ", title).strip()

    # Remove SAP cover-page prefix
    title = re.sub(r"^Setting Up\s+", "", title, flags=re.IGNORECASE)

    # Remove trailing scope item code:
    # (1MX), (1MX_DE), (1MX_US), etc.
    title = re.sub(r"\s*\([A-Z0-9]{2,6}(?:_[A-Z]{2})?\)\s*$", "", title)

    # Remove remaining public/confidential noise
    title = title.replace("| PUBLIC", "").replace("| PRIVATE", "").strip()

    return title


def is_noise_line(line: str) -> bool:
    cleaned = re.sub(r"\s+", " ", line).strip()

    if not cleaned:
        return True

    if cleaned in NOISE_LINES:
        return True

    if cleaned.startswith("SAP S/4HANA Cloud Public Edition"):
        return True

    if re.match(r"^\d{4}-\d{2}-\d{2}$", cleaned):
        return True

    if cleaned.startswith("©"):
        return True

    return False


def extract_title_from_setup_text(
    text: str, scope_item_id: str | None = None
) -> str | None:
    """
    Handles Setup PDF title patterns like:
    Setting Up Intercompany Sales Order Processing – International (1MX)
    """

    if scope_item_id:
        pattern = rf"Setting Up\s+(.+?)\s*\({re.escape(scope_item_id)}\)"
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)

        if match:
            raw = match.group(1)
            raw = raw.replace("\n", " ")
            return normalize_title(raw)

    # Generic fallback
    pattern = r"Setting Up\s+(.+?)\s*\([A-Z0-9]{2,6}(?:_[A-Z]{2})?\)"
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)

    if match:
        raw = match.group(1)
        raw = raw.replace("\n", " ")
        return normalize_title(raw)

    return None


def extract_title_from_test_script_text(
    text: str, scope_item_id: str | None = None
) -> str | None:
    """
    Handles Test Script title patterns like:
    Intercompany Sales Order Processing – International (1MX_DE)
    """

    if scope_item_id:
        pattern = rf"([A-Z][A-Za-z0-9 ,/&()\-–—]+?)\s*\({re.escape(scope_item_id)}(?:_[A-Z]{{2}})?\)"
        matches = re.findall(pattern, text)

        for raw in matches:
            title = normalize_title(raw)
            if is_valid_scope_title(title):
                return title

    # Generic fallback
    pattern = r"([A-Z][A-Za-z0-9 ,/&()\-–—]+?)\s*\([A-Z0-9]{2,6}(?:_[A-Z]{2})?\)"
    matches = re.findall(pattern, text)

    for raw in matches:
        title = normalize_title(raw)
        if is_valid_scope_title(title):
            return title

    return None


def is_valid_scope_title(title: str) -> bool:
    if not title:
        return False

    if len(title) < 10 or len(title) > 160:
        return False

    lower = title.lower()

    blocked = [
        "set-up instructions",
        "test script",
        "table of contents",
        "sap s/4hana",
        "public",
        "content",
        "purpose",
        "preparation",
        "configuration",
    ]

    if any(token in lower for token in blocked):
        return False

    # A real SAP scope item title usually contains words, not only codes/numbers
    if not re.search(r"[a-zA-Z]{4,}", title):
        return False

    return True


def extract_scope_item_title(
    test_script_text: str = "",
    setup_text: str = "",
    combined_text: str = "",
    scope_item_id: str | None = None,
) -> str | None:
    """
    Priority:
    1. Test Script title
    2. Setup title
    3. Combined text fallback
    """

    title = extract_title_from_test_script_text(test_script_text, scope_item_id)
    if title:
        return title

    title = extract_title_from_setup_text(setup_text, scope_item_id)
    if title:
        return title

    title = extract_title_from_test_script_text(combined_text, scope_item_id)
    if title:
        return title

    title = extract_title_from_setup_text(combined_text, scope_item_id)
    if title:
        return title

    return None
