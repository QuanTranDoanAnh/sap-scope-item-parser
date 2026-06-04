import re


def deduplicate(values: list[str]) -> list[str]:
    seen = set()
    result = []

    for value in values:
        value = re.sub(r"\s+", " ", value).strip(" -•\t")
        key = value.lower()

        if value and key not in seen:
            seen.add(key)
            result.append(value)

    return result


def extract_bullet_like_items(text: str, max_items: int = 50) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    results = []

    for line in lines:
        cleaned = re.sub(r"^[\-\*\u2022\d\.\)\s]+", "", line).strip()

        if 2 <= len(cleaned) <= 160:
            results.append(cleaned)

        if len(results) >= max_items:
            break

    return deduplicate(results)


def extract_fiori_apps(text: str) -> list[str]:
    patterns = [
        r"\bManage [A-Z][A-Za-z0-9 &/\-]+",
        r"\bCreate [A-Z][A-Za-z0-9 &/\-]+",
        r"\bDisplay [A-Z][A-Za-z0-9 &/\-]+",
        r"\bPost [A-Z][A-Za-z0-9 &/\-]+",
        r"\bChange [A-Z][A-Za-z0-9 &/\-]+",
        r"\bMonitor [A-Z][A-Za-z0-9 &/\-]+",
    ]

    results = []

    for pattern in patterns:
        results.extend(re.findall(pattern, text))

    return deduplicate([x[:120] for x in results])


def extract_scope_item_references(text: str) -> list[str]:
    """
    Finds possible SAP scope item references such as BD9, 1MX, 4MM.
    Keep this conservative to avoid too many false positives.
    """
    candidates = re.findall(r"\b[A-Z0-9]{2,4}\b", text)
    blocked = {"SAP", "ERP", "UAT", "SIT", "API", "PDF", "DOC", "ID"}

    return deduplicate(
        [c for c in candidates if c not in blocked and any(ch.isdigit() for ch in c)]
    )


def detect_accounting_impact(text: str) -> bool:
    keywords = [
        "accounting document",
        "journal entry",
        "general ledger",
        "g/l",
        "accounts payable",
        "accounts receivable",
        "billing document",
        "invoice",
        "ap accounting",
        "fi document",
    ]

    lower = text.lower()
    return any(keyword in lower for keyword in keywords)


def detect_integration_signals(text: str) -> list[str]:
    keywords = [
        "IDoc",
        "API",
        "OData",
        "SOAP",
        "Message Monitoring",
        "Application Interface Framework",
        "AIF",
        "integration",
        "replication",
        "interface",
    ]

    found = []

    lower = text.lower()
    for keyword in keywords:
        if keyword.lower() in lower:
            found.append(keyword)

    return deduplicate(found)
