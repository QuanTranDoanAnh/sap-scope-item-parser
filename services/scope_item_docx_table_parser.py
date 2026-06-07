import re
from dataclasses import dataclass, field
from typing import Any

from docx import Document


@dataclass
class ScopeItemTableExtractionResult:
    roles: list[str] = field(default_factory=list)
    master_data: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    process_steps: list[str] = field(default_factory=list)
    apps: list[str] = field(default_factory=list)

    role_records: list[dict[str, str]] = field(default_factory=list)
    master_data_records: list[dict[str, str]] = field(default_factory=list)
    dependency_records: list[dict[str, str]] = field(default_factory=list)
    process_step_records: list[dict[str, str]] = field(default_factory=list)


def extract_scope_item_tables_from_docx(
    docx_source: Any,
) -> ScopeItemTableExtractionResult:
    """
    Long-run DOCX table parser for SAP Best Practices Scope Item documents.

    Extracts:
    - Roles from Roles table
    - Master data from Master Data table
    - Dependencies from Business Conditions table
    - Process steps and apps from Overview Table

    docx_source can be:
    - file path
    - BytesIO
    - uploaded file-like object
    """

    document = Document(docx_source)
    result = ScopeItemTableExtractionResult()

    for table in document.tables:
        matrix = table_to_matrix(table)

        if not matrix:
            continue

        header_info = detect_header_row(matrix)

        if not header_info:
            continue

        header_row_index, headers = header_info
        data_rows = matrix[header_row_index + 1 :]

        if is_roles_table(headers):
            extract_roles_table(headers, data_rows, result)

        elif is_master_data_table(headers):
            extract_master_data_table(headers, data_rows, result)

        elif is_business_conditions_table(headers):
            extract_business_conditions_table(headers, data_rows, result)

        elif is_overview_table(headers):
            extract_overview_table(headers, data_rows, result)

    result.roles = dedupe_keep_order(result.roles)
    result.master_data = dedupe_keep_order(result.master_data)
    result.dependencies = dedupe_keep_order(result.dependencies)
    result.process_steps = dedupe_keep_order(result.process_steps)
    result.apps = dedupe_keep_order(result.apps)

    return result


# ---------------------------------------------------------------------
# Table helpers
# ---------------------------------------------------------------------


def table_to_matrix(table) -> list[list[str]]:
    rows: list[list[str]] = []

    for row in table.rows:
        values = [clean_cell_text(cell.text) for cell in row.cells]

        if any(values):
            rows.append(values)

    return rows


def clean_cell_text(text: str) -> str:
    text = text or ""
    text = text.replace("\xa0", " ")
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_header(text: str) -> str:
    text = clean_cell_text(text).lower()
    text = text.replace("/", " ")
    text = text.replace("-", " ")
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_headers(row: list[str]) -> list[str]:
    return [normalize_header(cell) for cell in row]


def detect_header_row(matrix: list[list[str]]) -> tuple[int, list[str]] | None:
    """
    SAP DOCX tables sometimes have title/blank rows before the real header.
    This scans the first few rows and returns the most likely header row.
    """

    max_scan = min(len(matrix), 5)

    for idx in range(max_scan):
        headers = normalize_headers(matrix[idx])

        if (
            is_roles_table(headers)
            or is_master_data_table(headers)
            or is_business_conditions_table(headers)
            or is_overview_table(headers)
        ):
            return idx, headers

    return None


def find_col(headers: list[str], required_terms: list[str]) -> int | None:
    for idx, header in enumerate(headers):
        if all(term in header for term in required_terms):
            return idx

    return None


def get_cell(row: list[str], idx: int | None) -> str:
    if idx is None:
        return ""

    if idx >= len(row):
        return ""

    return clean_cell_text(row[idx])


def clean_value(value: str) -> str:
    value = clean_cell_text(value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def dedupe_keep_order(values: list[str]) -> list[str]:
    seen = set()
    result = []

    for value in values:
        cleaned = clean_value(value)

        if not cleaned:
            continue

        key = cleaned.lower()

        if key not in seen:
            seen.add(key)
            result.append(cleaned)

    return result


def split_multiline_values(text: str) -> list[str]:
    text = clean_cell_text(text)

    if not text:
        return []

    values = []

    for line in text.splitlines():
        line = clean_value(line)
        if line:
            values.append(line)

    return values


# ---------------------------------------------------------------------
# Table detection
# ---------------------------------------------------------------------


def is_roles_table(headers: list[str]) -> bool:
    return (
        find_col(headers, ["name", "role", "template"]) is not None
        and find_col(headers, ["id", "role", "template"]) is not None
    )


def is_master_data_table(headers: list[str]) -> bool:
    return (
        find_col(headers, ["data"]) is not None
        and find_col(headers, ["sample", "value"]) is not None
    )


def is_business_conditions_table(headers: list[str]) -> bool:
    return (
        find_col(headers, ["scope", "item"]) is not None
        and find_col(headers, ["business", "condition"]) is not None
    )


def is_overview_table(headers: list[str]) -> bool:
    return (
        find_col(headers, ["process", "step"]) is not None
        and find_col(headers, ["business", "role"]) is not None
        and find_col(headers, ["transaction", "app"]) is not None
    )


# ---------------------------------------------------------------------
# Roles table
# ---------------------------------------------------------------------


def extract_roles_table(
    headers: list[str],
    rows: list[list[str]],
    result: ScopeItemTableExtractionResult,
) -> None:
    name_idx = find_col(headers, ["name", "role", "template"])
    id_idx = find_col(headers, ["id", "role", "template"])
    space_name_idx = find_col(headers, ["name", "launchpad", "space"])
    space_id_idx = find_col(headers, ["id", "launchpad", "space"])

    for row in rows:
        role_name = get_cell(row, name_idx)
        role_id = get_cell(row, id_idx)
        launchpad_space_name = get_cell(row, space_name_idx)
        launchpad_space_id = get_cell(row, space_id_idx)

        if not role_name:
            continue

        if role_name.lower().startswith("name"):
            continue

        display = role_name

        if role_id:
            display = f"{role_name} ({role_id})"

        result.roles.append(display)

        result.role_records.append(
            {
                "role_name": role_name,
                "role_template_id": role_id,
                "launchpad_space_name": launchpad_space_name,
                "launchpad_space_id": launchpad_space_id,
            }
        )


# ---------------------------------------------------------------------
# Master data table
# ---------------------------------------------------------------------


def extract_master_data_table(
    headers: list[str],
    rows: list[list[str]],
    result: ScopeItemTableExtractionResult,
) -> None:
    data_idx = find_col(headers, ["data"])
    sample_idx = find_col(headers, ["sample", "value"])
    details_idx = find_col(headers, ["details"])
    comments_idx = find_col(headers, ["comments"])

    for row in rows:
        data_name = get_cell(row, data_idx)
        sample_value = get_cell(row, sample_idx)
        details = get_cell(row, details_idx)
        comments = get_cell(row, comments_idx)

        if not data_name:
            continue

        if data_name.lower() == "data":
            continue

        result.master_data.append(data_name)

        result.master_data_records.append(
            {
                "data": data_name,
                "sample_value": sample_value,
                "details": details,
                "comments": comments,
            }
        )


# ---------------------------------------------------------------------
# Business Conditions table -> Dependencies
# ---------------------------------------------------------------------


def extract_business_conditions_table(
    headers: list[str],
    rows: list[list[str]],
    result: ScopeItemTableExtractionResult,
) -> None:
    scope_item_idx = find_col(headers, ["scope", "item"])
    condition_idx = find_col(headers, ["business", "condition"])

    for row in rows:
        scope_item_text = get_cell(row, scope_item_idx)
        business_condition = get_cell(row, condition_idx)

        if not scope_item_text:
            continue

        dependencies = parse_scope_item_references(scope_item_text)

        for dependency in dependencies:
            result.dependencies.append(dependency)

            result.dependency_records.append(
                {
                    "scope_item": dependency,
                    "business_condition": business_condition,
                }
            )


def parse_scope_item_references(text: str) -> list[str]:
    """
    Parses text like:

    J60 - Accounts Payable and/or
    J78 - Advanced Cash Operations and
    BFB - Basic Cash Operations

    into:
    J60 - Accounts Payable
    J78 - Advanced Cash Operations
    BFB - Basic Cash Operations
    """

    text = clean_cell_text(text)
    text = text.replace("\n", " ")

    pattern = re.compile(r"(?<![A-Z0-9])([A-Z0-9]{2,4})\s*-\s*")
    matches = list(pattern.finditer(text))

    if not matches:
        return []

    results: list[str] = []

    for idx, match in enumerate(matches):
        code = match.group(1)

        title_start = match.end()
        title_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)

        title = text[title_start:title_end]
        title = clean_dependency_title(title)

        if title:
            results.append(f"{code} - {title}")
        else:
            results.append(code)

    return dedupe_keep_order(results)


def clean_dependency_title(title: str) -> str:
    title = clean_value(title)

    title = re.sub(r"\s+(and/or|and|or)\s*$", "", title, flags=re.IGNORECASE)
    title = re.sub(r"\s+", " ", title)
    title = title.strip(" ,.;")

    return title


# ---------------------------------------------------------------------
# Overview Table -> Process steps and apps
# ---------------------------------------------------------------------


def extract_overview_table(
    headers: list[str],
    rows: list[list[str]],
    result: ScopeItemTableExtractionResult,
) -> None:
    step_idx = find_col(headers, ["process", "step"])
    role_idx = find_col(headers, ["business", "role"])
    app_idx = find_col(headers, ["transaction", "app"])
    expected_idx = find_col(headers, ["expected", "results"])

    current_group = ""

    for row in rows:
        step_raw = get_cell(row, step_idx)
        role = get_cell(row, role_idx)
        app_text = get_cell(row, app_idx)
        expected_result = get_cell(row, expected_idx)

        if not step_raw:
            continue

        if is_overview_group_row(step_raw, role, app_text, expected_result):
            current_group = clean_process_step_name(step_raw)
            continue

        step_name = clean_process_step_name(step_raw)

        if step_name:
            result.process_steps.append(step_name)

            result.process_step_records.append(
                {
                    "process_group": current_group,
                    "process_step": step_name,
                    "business_role": role,
                    "transaction_app": app_text,
                    "expected_result": expected_result,
                }
            )

        apps = parse_apps(app_text)

        for app in apps:
            result.apps.append(app)


def is_overview_group_row(
    step_raw: str,
    role: str,
    app_text: str,
    expected_result: str,
) -> bool:
    if not step_raw:
        return False

    if role or app_text or expected_result:
        return False

    # Examples:
    # Outgoing Integration
    # Incoming Integration
    # Route Payment Transaction Messages Initiated by SAP Systems
    return True


def clean_process_step_name(text: str) -> str:
    text = clean_value(text)

    text = re.sub(r"\s*\[page\s*\]\s*\d+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*\[page\s*\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def parse_apps(app_text: str) -> list[str]:
    app_text = clean_cell_text(app_text)

    if not app_text:
        return []

    raw_values: list[str] = []

    for line in app_text.splitlines():
        line = clean_value(line)

        if not line:
            continue

        # Keep app name with Fiori ID if present:
        # Manage Bank Statements (F1564)
        raw_values.append(line)

    apps: list[str] = []

    for value in raw_values:
        parts = [part.strip() for part in re.split(r"\s*/\s*", value) if part.strip()]
        apps.extend(parts)

    return dedupe_keep_order(apps)
