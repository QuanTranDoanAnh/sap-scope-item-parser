from typing import Any


INTEGRATION_KEYWORDS = [
    "integration",
    "interface",
    "api",
    "idoc",
    "edi",
    "bapi",
    "odata",
    "web service",
    "middleware",
    "sap btp",
    "cpi",
    "cloud integration",
    "external system",
    "third party",
    "bank",
    "warehouse management",
    "fieldglass",
    "business network",
]

EXTENSION_KEYWORDS = [
    "custom",
    "customize",
    "customized",
    "customization",
    "enhancement",
    "extension",
    "develop",
    "development",
    "bespoke",
    "specific logic",
    "special logic",
    "workflow approval",
    "custom approval",
    "custom field",
    "custom report",
    "custom screen",
    "non-standard",
]

CONFIGURATION_KEYWORDS = [
    "configure",
    "configuration",
    "setting",
    "setup",
    "determination",
    "rule",
    "pricing",
    "output",
    "tax",
    "release strategy",
    "approval",
    "tolerance",
    "variant",
    "condition",
    "account determination",
    "payment term",
]

HIGH_RISK_KEYWORDS = [
    "real-time",
    "legacy",
    "migration",
    "complex",
    "multi-country",
    "multi-company",
    "intercompany",
    "tax localization",
    "statutory",
    "regulatory",
    "bank integration",
    "external warehouse",
    "custom workflow",
]


def classify_fit_gap_for_requirement(
    row: dict[str, Any],
    keyword_rules: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """
    Classify one requirement coverage row into fit-gap status.

    Input row should come from requirement_coverage_service.analyze_requirement_coverage().
    """
    keyword_rules = keyword_rules or {}

    integration_keywords = keyword_rules.get("INTEGRATION", INTEGRATION_KEYWORDS)
    extension_keywords = keyword_rules.get("EXTENSION", EXTENSION_KEYWORDS)
    configuration_keywords = keyword_rules.get("CONFIGURATION", CONFIGURATION_KEYWORDS)
    high_risk_keywords = keyword_rules.get("HIGH_RISK", HIGH_RISK_KEYWORDS)

    requirement_text = row.get("requirement_text") or ""
    process_name = row.get("process_name") or ""
    coverage_status = row.get("coverage_status") or "UNCOVERED"
    best_score = float(row.get("best_score") or 0)
    supporting_scope_items = row.get("supporting_scope_items") or []

    text = f"{requirement_text} {process_name}".lower()

    integration_hit = any(keyword in text for keyword in integration_keywords)
    extension_hit = any(keyword in text for keyword in extension_keywords)
    config_hit = any(keyword in text for keyword in configuration_keywords)
    high_risk_hit = any(keyword in text for keyword in high_risk_keywords)

    has_standard_scope = bool(row.get("best_scope_item_code"))

    if coverage_status == "UNCOVERED":
        fit_gap_status = "UNCOVERED"
        reason = (
            "No reliable SAP standard Scope Item match was found for this requirement."
        )
        action = (
            "Treat as potential gap. Clarify requirement and assess whether extension, "
            "integration, workaround, or scope exclusion is needed."
        )

    elif extension_hit:
        fit_gap_status = "EXTENSION_REQUIRED"
        reason = (
            "The requirement contains extension/customization signals such as custom logic, "
            "custom fields, custom workflow, or bespoke development."
        )
        action = (
            "Review against SAP Clean Core principles. Prefer SAP standard configuration first; "
            "if not sufficient, assess side-by-side extension on SAP BTP."
        )

    elif integration_hit:
        fit_gap_status = "INTEGRATION_REQUIRED"
        reason = (
            "The requirement contains integration signals involving external systems, APIs, "
            "IDocs, EDI, middleware, banks, warehouses, or third-party platforms."
        )
        action = (
            "Assess integration architecture, source/target systems, interface pattern, "
            "data ownership, monitoring, and SAP BTP/SAP Integration Suite fit."
        )

    elif coverage_status == "COVERED" and best_score >= 0.60 and has_standard_scope:
        fit_gap_status = "FIT_TO_STANDARD"
        reason = "A strong SAP standard Scope Item match was found with sufficient coverage confidence."
        action = "Include the matched Scope Item in the project scope and validate in Fit-to-Standard workshop."

    elif coverage_status in ["COVERED", "PARTIALLY_COVERED"] and config_hit:
        fit_gap_status = "CONFIGURATION_REQUIRED"
        reason = "A standard Scope Item match exists, but the requirement includes configuration or rule-setting signals."
        action = "Include the matched Scope Item and assess required configuration activities during Explore/Realize."

    elif coverage_status == "PARTIALLY_COVERED":
        fit_gap_status = "CONFIGURATION_REQUIRED"
        reason = "The requirement is partially covered by standard Scope Items. It likely needs configuration validation."
        action = "Review matched Scope Item evidence and confirm whether SAP standard configuration is sufficient."

    elif coverage_status == "WEAK":
        fit_gap_status = "MANUAL_REVIEW"
        reason = "Only weak Scope Item coverage was found. The requirement cannot be classified confidently."
        action = "Consultant should manually review SAP Best Practice evidence and decide fit, gap, or clarification."

    else:
        fit_gap_status = "MANUAL_REVIEW"
        reason = (
            "The requirement has ambiguous coverage and requires consultant assessment."
        )
        action = "Manually validate the requirement against SAP standard process, configuration, extension, and integration options."

    complexity_signal = classify_complexity_signal(
        fit_gap_status=fit_gap_status,
        integration_hit=integration_hit,
        extension_hit=extension_hit,
        config_hit=config_hit,
        high_risk_hit=high_risk_hit,
        supporting_scope_items=supporting_scope_items,
    )

    risk_level = classify_risk_level(
        fit_gap_status=fit_gap_status,
        coverage_status=coverage_status,
        best_score=best_score,
        high_risk_hit=high_risk_hit,
    )

    return {
        **row,
        "fit_gap_status": fit_gap_status,
        "fit_gap_reason": reason,
        "recommended_action": action,
        "complexity_signal": complexity_signal,
        "risk_level": risk_level,
    }


def classify_complexity_signal(
    fit_gap_status: str,
    integration_hit: bool,
    extension_hit: bool,
    config_hit: bool,
    high_risk_hit: bool,
    supporting_scope_items: list[dict],
) -> str:
    if extension_hit or fit_gap_status == "EXTENSION_REQUIRED":
        return "HIGH"

    if integration_hit or fit_gap_status == "INTEGRATION_REQUIRED":
        return "HIGH" if high_risk_hit else "MEDIUM"

    if high_risk_hit:
        return "HIGH"

    if config_hit or fit_gap_status == "CONFIGURATION_REQUIRED":
        return "MEDIUM"

    if len(supporting_scope_items) >= 3:
        return "MEDIUM"

    return "LOW"


def classify_risk_level(
    fit_gap_status: str,
    coverage_status: str,
    best_score: float,
    high_risk_hit: bool,
) -> str:
    if fit_gap_status in ["EXTENSION_REQUIRED", "UNCOVERED"]:
        return "HIGH"

    if fit_gap_status == "INTEGRATION_REQUIRED":
        return "HIGH" if high_risk_hit else "MEDIUM"

    if coverage_status == "WEAK":
        return "MEDIUM"

    if best_score < 0.45:
        return "MEDIUM"

    if high_risk_hit:
        return "MEDIUM"

    return "LOW"


def classify_fit_gap_for_coverage_rows(
    coverage_rows: list[dict[str, Any]],
    keyword_rules: dict[str, list[str]] | None = None,
) -> list[dict[str, Any]]:
    return [
        classify_fit_gap_for_requirement(row, keyword_rules=keyword_rules)
        for row in coverage_rows
    ]


def summarize_fit_gap(rows: list[dict[str, Any]]) -> dict[str, Any]:
    status_counts = {
        "FIT_TO_STANDARD": 0,
        "CONFIGURATION_REQUIRED": 0,
        "INTEGRATION_REQUIRED": 0,
        "EXTENSION_REQUIRED": 0,
        "MANUAL_REVIEW": 0,
        "UNCOVERED": 0,
    }

    risk_counts = {
        "LOW": 0,
        "MEDIUM": 0,
        "HIGH": 0,
    }

    business_area_summary: dict[str, dict[str, Any]] = {}

    for row in rows:
        status = row.get("fit_gap_status") or "MANUAL_REVIEW"
        risk = row.get("risk_level") or "MEDIUM"
        area = row.get("business_area") or "Unclassified"

        status_counts[status] = status_counts.get(status, 0) + 1
        risk_counts[risk] = risk_counts.get(risk, 0) + 1

        if area not in business_area_summary:
            business_area_summary[area] = {
                "business_area": area,
                "total": 0,
                "fit_to_standard": 0,
                "configuration_required": 0,
                "integration_required": 0,
                "extension_required": 0,
                "manual_review": 0,
                "uncovered": 0,
                "high_risk": 0,
            }

        business_area_summary[area]["total"] += 1

        if status == "FIT_TO_STANDARD":
            business_area_summary[area]["fit_to_standard"] += 1
        elif status == "CONFIGURATION_REQUIRED":
            business_area_summary[area]["configuration_required"] += 1
        elif status == "INTEGRATION_REQUIRED":
            business_area_summary[area]["integration_required"] += 1
        elif status == "EXTENSION_REQUIRED":
            business_area_summary[area]["extension_required"] += 1
        elif status == "UNCOVERED":
            business_area_summary[area]["uncovered"] += 1
        else:
            business_area_summary[area]["manual_review"] += 1

        if risk == "HIGH":
            business_area_summary[area]["high_risk"] += 1

    total = len(rows) or 1

    fit_standard_rate = round(
        status_counts["FIT_TO_STANDARD"] / total,
        4,
    )

    standard_or_config_rate = round(
        (status_counts["FIT_TO_STANDARD"] + status_counts["CONFIGURATION_REQUIRED"])
        / total,
        4,
    )

    return {
        "total_requirements": len(rows),
        "status_counts": status_counts,
        "risk_counts": risk_counts,
        "fit_standard_rate": fit_standard_rate,
        "standard_or_config_rate": standard_or_config_rate,
        "business_area_summary": list(business_area_summary.values()),
    }
