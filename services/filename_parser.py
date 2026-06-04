import re
from pathlib import Path
from models.document import DocumentType


def infer_document_type(filename: str) -> DocumentType:
    lower = filename.lower()

    if any(token in lower for token in ["set-up", "setup", "set_up", "configuration"]):
        return DocumentType.SETUP_INSTRUCTION

    if any(token in lower for token in ["bpd", "test", "script"]):
        return DocumentType.TEST_SCRIPT

    if lower.endswith(".docx"):
        return DocumentType.TEST_SCRIPT

    if lower.endswith(".pdf"):
        return DocumentType.SETUP_INSTRUCTION

    return DocumentType.UNKNOWN


def parse_sap_filename(filename: str) -> dict:
    """
    Examples:
    - 1MX_S4CLD2602_BPD_EN_DE.docx
    - 1MX_Set-Up_EN_DE.pdf
    - 1B6_S4CLD2602_BPD_EN_US.docx
    """

    stem = Path(filename).stem
    parts = re.split(r"[_\-\s]+", stem)

    result = {
        "scope_item_id": None,
        "release_version": None,
        "language": None,
        "country": None,
        "document_type": infer_document_type(filename),
    }

    if parts:
        first = parts[0].upper()
        if re.match(r"^[A-Z0-9]{2,6}$", first):
            result["scope_item_id"] = first

    release_match = re.search(r"(S4CLD|S4HANA|CLD)?(\d{4})", stem, re.IGNORECASE)
    if release_match:
        result["release_version"] = release_match.group(0).upper()

    language_candidates = {"EN", "DE", "FR", "JA", "VI", "ES", "IT", "PT", "ZH"}
    country_pattern = re.compile(r"^[A-Z]{2}$")

    for token in parts:
        token_upper = token.upper()

        if token_upper in language_candidates:
            result["language"] = token_upper

        if country_pattern.match(token_upper):
            result["country"] = token_upper

    return result
