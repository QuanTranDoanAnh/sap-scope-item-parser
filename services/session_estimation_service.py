from typing import Any


def classify_workstream(title: str | None, evidence: str | None = "") -> str:
    text = f"{title or ''} {evidence or ''}".lower()

    if any(
        x in text
        for x in [
            "sales",
            "billing",
            "customer invoice",
            "delivery",
            "order-to-cash",
            "intercompany sales",
        ]
    ):
        return "Sales"

    if any(
        x in text
        for x in [
            "purchase",
            "procurement",
            "supplier",
            "goods receipt",
            "invoice verification",
        ]
    ):
        return "Sourcing and Procurement"

    if any(
        x in text
        for x in [
            "inventory",
            "stock",
            "warehouse",
            "physical inventory",
            "goods movement",
        ]
    ):
        return "Supply Chain"

    if any(
        x in text
        for x in [
            "production",
            "manufacturing",
            "mrp",
            "make-to-stock",
            "make-to-order",
        ]
    ):
        return "Manufacturing"

    if any(
        x in text
        for x in [
            "accounts payable",
            "accounts receivable",
            "general ledger",
            "journal",
            "payment",
            "financial",
        ]
    ):
        return "Finance"

    if any(x in text for x in ["project", "professional services", "customer project"]):
        return "Project Services"

    if any(x in text for x in ["maintenance", "service order", "technician"]):
        return "Asset Management / Service"

    return "Cross-Application"


def calculate_complexity(candidate: dict[str, Any]) -> str:
    final_score = float(candidate.get("final_score") or 0)
    graph_score = float(candidate.get("graph_score") or 0)
    evidence = (candidate.get("best_evidence") or "").lower()
    title = (candidate.get("title") or "").lower()

    complexity_points = 0

    if final_score >= 0.75:
        complexity_points += 1

    if graph_score >= 0.30:
        complexity_points += 1

    if any(
        x in evidence or x in title
        for x in ["intercompany", "integration", "idoc", "approval", "workflow"]
    ):
        complexity_points += 2

    if any(
        x in evidence or x in title
        for x in [
            "accounting",
            "journal",
            "accounts payable",
            "accounts receivable",
            "invoice",
        ]
    ):
        complexity_points += 1

    if any(
        x in evidence or x in title
        for x in ["configuration", "setup", "business rule", "determination"]
    ):
        complexity_points += 1

    if complexity_points <= 1:
        return "Simple"

    if complexity_points <= 3:
        return "Medium"

    return "Complex"


def estimate_effort_by_complexity(
    complexity: str,
    effort_profiles: dict[str, dict[str, float]] | None = None,
) -> dict[str, float]:
    effort_profiles = effort_profiles or {}

    if complexity in effort_profiles:
        return effort_profiles[complexity]

    if complexity == "Simple":
        return {
            "explore": 1.0,
            "realize": 3.0,
            "test": 2.0,
            "deploy": 1.0,
        }

    if complexity == "Medium":
        return {
            "explore": 2.0,
            "realize": 6.0,
            "test": 4.0,
            "deploy": 2.0,
        }

    return {
        "explore": 3.0,
        "realize": 10.0,
        "test": 6.0,
        "deploy": 3.0,
    }


def apply_consultant_override(
    candidate: dict[str, Any], complexity: str, effort: dict[str, float]
) -> tuple[str, dict[str, float]]:
    complexity_override = candidate.get("complexity_override")
    effort_low_override = candidate.get("effort_low_override")
    effort_high_override = candidate.get("effort_high_override")

    if complexity_override:
        complexity = complexity_override
        effort = estimate_effort_by_complexity(complexity)

    if effort_low_override and effort_high_override:
        total = (float(effort_low_override) + float(effort_high_override)) / 2
        effort = {
            "explore": round(total * 0.15, 2),
            "realize": round(total * 0.50, 2),
            "test": round(total * 0.25, 2),
            "deploy": round(total * 0.10, 2),
        }

    return complexity, effort


def estimate_reviewed_candidate(
    candidate: dict[str, Any],
    effort_profiles: dict[str, dict[str, float]] | None = None,
) -> dict[str, Any]:
    title = candidate.get("title")
    evidence = candidate.get("best_evidence")

    workstream = classify_workstream(title, evidence)
    complexity = calculate_complexity(candidate)
    effort = estimate_effort_by_complexity(
        complexity,
        effort_profiles=effort_profiles,
    )

    complexity, effort = apply_consultant_override(candidate, complexity, effort)

    total = sum(effort.values())

    return {
        "scope_item_code": candidate.get("scope_item_code"),
        "title": title,
        "review_status": candidate.get("review_status"),
        "workstream": workstream,
        "complexity_class": complexity,
        "effort_explore": effort["explore"],
        "effort_realize": effort["realize"],
        "effort_test": effort["test"],
        "effort_deploy": effort["deploy"],
        "effort_total": total,
        "estimation_basis": {
            "final_score": candidate.get("final_score"),
            "semantic_score": candidate.get("semantic_score"),
            "lexical_score": candidate.get("lexical_score"),
            "graph_score": candidate.get("graph_score"),
            "rule_boost": candidate.get("rule_boost"),
            "matched_intents": candidate.get("matched_intents"),
            "recall_source": candidate.get("recall_source"),
        },
        "assumptions": candidate.get("assumptions"),
        "exclusions": candidate.get("exclusions"),
        "consultant_comment": candidate.get("consultant_comment"),
    }


def estimate_session_candidates(
    candidates: list[dict[str, Any]],
    effort_profiles: dict[str, dict[str, float]] | None = None,
) -> list[dict[str, Any]]:
    reviewed = [
        candidate
        for candidate in candidates
        if candidate.get("review_status") in ["ACCEPTED", "OPTIONAL"]
    ]

    return [
        estimate_reviewed_candidate(
            candidate,
            effort_profiles=effort_profiles,
        )
        for candidate in reviewed
    ]


def summarize_effort_by_workstream(
    estimates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}

    for row in estimates:
        workstream = row["workstream"]

        if workstream not in grouped:
            grouped[workstream] = {
                "workstream": workstream,
                "scope_item_count": 0,
                "effort_explore": 0.0,
                "effort_realize": 0.0,
                "effort_test": 0.0,
                "effort_deploy": 0.0,
                "effort_total": 0.0,
            }

        grouped[workstream]["scope_item_count"] += 1
        grouped[workstream]["effort_explore"] += row["effort_explore"]
        grouped[workstream]["effort_realize"] += row["effort_realize"]
        grouped[workstream]["effort_test"] += row["effort_test"]
        grouped[workstream]["effort_deploy"] += row["effort_deploy"]
        grouped[workstream]["effort_total"] += row["effort_total"]

    return list(grouped.values())


def summarize_effort_by_phase(estimates: list[dict[str, Any]]) -> dict[str, float]:
    return {
        "Explore": sum(row["effort_explore"] for row in estimates),
        "Realize": sum(row["effort_realize"] for row in estimates),
        "Test": sum(row["effort_test"] for row in estimates),
        "Deploy": sum(row["effort_deploy"] for row in estimates),
        "Total": sum(row["effort_total"] for row in estimates),
    }
