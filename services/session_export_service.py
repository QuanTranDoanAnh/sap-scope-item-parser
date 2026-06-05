from io import BytesIO

import pandas as pd


def build_estimation_excel_bytes(
    session: dict,
    candidates: list[dict],
    estimates: list[dict],
    workstream_summary: list[dict],
    phase_summary: dict,
) -> bytes:
    output = BytesIO()

    session_df = pd.DataFrame(
        [
            {
                "session_id": session.get("id"),
                "session_name": session.get("session_name"),
                "status": session.get("status"),
                "created_by": session.get("created_by"),
                "created_at": session.get("created_at"),
                "requirement_text": session.get("requirement_text"),
            }
        ]
    )

    candidates_df = pd.DataFrame(candidates)
    estimates_df = pd.DataFrame(estimates)
    workstream_df = pd.DataFrame(workstream_summary)
    phase_df = pd.DataFrame(
        [{"phase": key, "effort": value} for key, value in phase_summary.items()]
    )

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        session_df.to_excel(writer, sheet_name="session", index=False)
        candidates_df.to_excel(writer, sheet_name="review_candidates", index=False)
        estimates_df.to_excel(writer, sheet_name="scope_estimates", index=False)
        workstream_df.to_excel(writer, sheet_name="workstream_summary", index=False)
        phase_df.to_excel(writer, sheet_name="phase_summary", index=False)

    return output.getvalue()


def build_dda_style_summary_text(
    session: dict,
    estimates: list[dict],
    workstream_summary: list[dict],
    phase_summary: dict,
) -> str:
    accepted_count = len(
        [row for row in estimates if row.get("review_status") == "ACCEPTED"]
    )
    optional_count = len(
        [row for row in estimates if row.get("review_status") == "OPTIONAL"]
    )

    lines = []

    lines.append("# SAP Digital Discovery Assessment Style Scope Summary")
    lines.append("")
    lines.append(f"## Session")
    lines.append(f"- Session Name: {session.get('session_name')}")
    lines.append(f"- Status: {session.get('status')}")
    lines.append(f"- Created By: {session.get('created_by') or ''}")
    lines.append("")
    lines.append("## Customer Requirement")
    lines.append(session.get("requirement_text") or "")
    lines.append("")
    lines.append("## Scope Summary")
    lines.append(f"- Accepted Scope Items: {accepted_count}")
    lines.append(f"- Optional Scope Items: {optional_count}")
    lines.append(
        f"- Total Estimated Effort: {phase_summary.get('Total', 0)} consultant-days"
    )
    lines.append("")
    lines.append("## Effort by Phase")
    for phase, effort in phase_summary.items():
        lines.append(f"- {phase}: {effort} consultant-days")
    lines.append("")
    lines.append("## Effort by Workstream")
    for row in workstream_summary:
        lines.append(
            f"- {row['workstream']}: {row['scope_item_count']} scope items, "
            f"{row['effort_total']} consultant-days"
        )
    lines.append("")
    lines.append("## Reviewed Scope Items")

    for row in estimates:
        lines.append("")
        lines.append(f"### {row.get('scope_item_code')} - {row.get('title')}")
        lines.append(f"- Review Status: {row.get('review_status')}")
        lines.append(f"- Workstream: {row.get('workstream')}")
        lines.append(f"- Complexity: {row.get('complexity_class')}")
        lines.append(f"- Effort Total: {row.get('effort_total')} consultant-days")
        lines.append(f"- Explore: {row.get('effort_explore')}")
        lines.append(f"- Realize: {row.get('effort_realize')}")
        lines.append(f"- Test: {row.get('effort_test')}")
        lines.append(f"- Deploy: {row.get('effort_deploy')}")

        if row.get("assumptions"):
            lines.append(f"- Assumptions: {row.get('assumptions')}")

        if row.get("exclusions"):
            lines.append(f"- Exclusions: {row.get('exclusions')}")

        if row.get("consultant_comment"):
            lines.append(f"- Consultant Comment: {row.get('consultant_comment')}")

    return "\n".join(lines)
