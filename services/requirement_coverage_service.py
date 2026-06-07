from collections import defaultdict
from typing import Any


def classify_coverage_status(best_score: float, match_count: int) -> str:
    """
    MVP coverage classification.

    Interpretation:
    - COVERED: strong direct match
    - PARTIALLY_COVERED: reasonable match but should be reviewed
    - WEAK: low confidence match
    - UNCOVERED: no useful match
    """

    if best_score >= 0.75:
        return "COVERED"

    if best_score >= 0.55:
        return "PARTIALLY_COVERED"

    if best_score >= 0.35 or match_count > 0:
        return "WEAK"

    return "UNCOVERED"


def build_coverage_reason(
    status: str,
    best_score: float,
    match_count: int,
    best_scope_item_code: str | None,
    best_scope_item_title: str | None,
) -> str:
    if status == "COVERED":
        return (
            f"Strong match found with Scope Item {best_scope_item_code} - "
            f"{best_scope_item_title}. Best score: {best_score:.4f}."
        )

    if status == "PARTIALLY_COVERED":
        return (
            f"Potential match found with Scope Item {best_scope_item_code} - "
            f"{best_scope_item_title}, but consultant validation is recommended. "
            f"Best score: {best_score:.4f}."
        )

    if status == "WEAK":
        if best_scope_item_code:
            return (
                f"Only weak match found with Scope Item {best_scope_item_code} - "
                f"{best_scope_item_title}. Best score: {best_score:.4f}. "
                f"Manual fit-gap review is required."
            )

        return "No strong Scope Item match found. Manual fit-gap review is required."

    return "No Scope Item match found. This requirement may require manual assessment, extension, or clarification."


def recommend_action(status: str) -> str:
    if status == "COVERED":
        return "Include best matched Scope Item in review scope."

    if status == "PARTIALLY_COVERED":
        return "Review evidence and decide whether matched Scope Item is sufficient."

    if status == "WEAK":
        return "Perform consultant review; check if requirement needs configuration, extension, or integration."

    return "Mark as open gap or request clarification from customer."


def analyze_requirement_coverage(
    requirements: list[dict[str, Any]],
    matches: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Produces one coverage row per extracted requirement.
    """

    matches_by_requirement: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for match in matches:
        requirement_id = match.get("extracted_requirement_id")

        if requirement_id:
            matches_by_requirement[requirement_id].append(match)

    coverage_rows: list[dict[str, Any]] = []

    for req in requirements:
        req_id = req.get("id")
        req_matches = matches_by_requirement.get(req_id, [])

        sorted_matches = sorted(
            req_matches,
            key=lambda x: float(x.get("final_score") or 0),
            reverse=True,
        )

        best_match = sorted_matches[0] if sorted_matches else None
        best_score = float(best_match.get("final_score") or 0) if best_match else 0.0
        match_count = len(sorted_matches)

        best_scope_item_code = best_match.get("scope_item_code") if best_match else None
        best_scope_item_title = best_match.get("title") if best_match else None

        status = classify_coverage_status(
            best_score=best_score,
            match_count=match_count,
        )

        supporting_scope_items = [
            {
                "scope_item_code": match.get("scope_item_code"),
                "title": match.get("title"),
                "final_score": match.get("final_score"),
                "semantic_score": match.get("semantic_score"),
                "lexical_score": match.get("lexical_score"),
                "graph_score": match.get("graph_score"),
                "best_evidence": match.get("best_evidence"),
                "source_file": match.get("source_file"),
            }
            for match in sorted_matches[:5]
        ]

        coverage_rows.append(
            {
                "extraction_session_id": req.get("extraction_session_id"),
                "extracted_requirement_id": req_id,
                "requirement_code": req.get("requirement_code"),
                "business_area": req.get("business_area"),
                "process_name": req.get("process_name"),
                "requirement_text": req.get("requirement_text"),
                "best_scope_item_code": best_scope_item_code,
                "best_scope_item_title": best_scope_item_title,
                "best_score": round(best_score, 4),
                "match_count": match_count,
                "coverage_status": status,
                "coverage_reason": build_coverage_reason(
                    status=status,
                    best_score=best_score,
                    match_count=match_count,
                    best_scope_item_code=best_scope_item_code,
                    best_scope_item_title=best_scope_item_title,
                ),
                "recommended_action": recommend_action(status),
                "supporting_scope_items": supporting_scope_items,
            }
        )

    return coverage_rows


def summarize_coverage(coverage_rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(coverage_rows)

    counts = {
        "COVERED": 0,
        "PARTIALLY_COVERED": 0,
        "WEAK": 0,
        "UNCOVERED": 0,
    }

    business_area_summary: dict[str, dict[str, Any]] = {}

    for row in coverage_rows:
        status = row.get("coverage_status") or "UNCOVERED"
        counts[status] = counts.get(status, 0) + 1

        area = row.get("business_area") or "Unclassified"

        if area not in business_area_summary:
            business_area_summary[area] = {
                "business_area": area,
                "total": 0,
                "covered": 0,
                "partially_covered": 0,
                "weak": 0,
                "uncovered": 0,
                "coverage_rate": 0.0,
            }

        business_area_summary[area]["total"] += 1

        if status == "COVERED":
            business_area_summary[area]["covered"] += 1
        elif status == "PARTIALLY_COVERED":
            business_area_summary[area]["partially_covered"] += 1
        elif status == "WEAK":
            business_area_summary[area]["weak"] += 1
        else:
            business_area_summary[area]["uncovered"] += 1

    for area_row in business_area_summary.values():
        area_total = area_row["total"] or 1
        area_row["coverage_rate"] = round(
            (area_row["covered"] + area_row["partially_covered"] * 0.5) / area_total,
            4,
        )

    coverage_rate = 0.0

    if total:
        coverage_rate = round(
            (counts["COVERED"] + counts["PARTIALLY_COVERED"] * 0.5) / total,
            4,
        )

    return {
        "total_requirements": total,
        "covered": counts["COVERED"],
        "partially_covered": counts["PARTIALLY_COVERED"],
        "weak": counts["WEAK"],
        "uncovered": counts["UNCOVERED"],
        "coverage_rate": coverage_rate,
        "business_area_summary": list(business_area_summary.values()),
    }
