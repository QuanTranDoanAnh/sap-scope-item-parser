import pandas as pd
import streamlit as st

from repositories.requirement_repository import RequirementRepository
from repositories.rule_repository import RuleRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.requirement_coverage_service import (
    analyze_requirement_coverage,
    summarize_coverage,
)
from utils.project_context import require_active_project, show_active_project_banner

st.set_page_config(
    page_title="Requirement Coverage Analysis",
    page_icon="🧩",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

st.title("🧩 Requirement Coverage Analysis")

show_active_project_banner()
project_id = require_active_project()

repo = RequirementRepository()
rule_repo = RuleRepository()
active_rule_set = rule_repo.get_active_rule_set()
coverage_thresholds = rule_repo.get_coverage_thresholds(
    active_rule_set["id"] if active_rule_set else None
)

sessions = repo.list_extraction_sessions_by_project(project_id=project_id, limit=100)

if not sessions:
    st.warning("No requirement extraction sessions found.")
    st.stop()

session_options = {
    f"{s.get('session_name') or 'Unnamed'} | {s.get('extraction_method')} | {s.get('created_at')} | {s['id']}": s[
        "id"
    ]
    for s in sessions
}

selected_label = st.selectbox(
    "Select requirement extraction session",
    options=list(session_options.keys()),
)

extraction_session_id = session_options[selected_label]

session = repo.get_extraction_session(extraction_session_id)
requirements = repo.list_all_requirements(extraction_session_id)
matches = repo.list_requirement_scope_matches(extraction_session_id)

if not session:
    st.error("Could not load extraction session.")
    st.stop()

st.subheader("Session Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Session", session.get("session_name"))
col2.metric("Extracted Requirements", len(requirements))
col3.metric("Requirement-Scope Matches", len(matches))

if not requirements:
    st.warning("No extracted requirements found for this session.")
    st.stop()

if not matches:
    st.warning(
        "No requirement-to-scope matches found. Please run Requirement-to-Scope Matching first."
    )
    st.stop()

coverage_rows = analyze_requirement_coverage(
    requirements=requirements,
    matches=matches,
    thresholds=coverage_thresholds,
)

summary = summarize_coverage(coverage_rows)

st.divider()

st.subheader("Coverage Summary")

m1, m2, m3, m4, m5, m6 = st.columns(6)

m1.metric("Total", summary["total_requirements"])
m2.metric("Covered", summary["covered"])
m3.metric("Partially Covered", summary["partially_covered"])
m4.metric("Weak", summary["weak"])
m5.metric("Uncovered", summary["uncovered"])
m6.metric("Coverage Rate", f"{summary['coverage_rate'] * 100:.1f}%")

st.divider()

tab_matrix, tab_business_area, tab_gaps, tab_details = st.tabs(
    [
        "Coverage Matrix",
        "Business Area Summary",
        "Gaps / Weak Coverage",
        "Requirement Details",
    ]
)

with tab_matrix:
    st.subheader("Requirement Coverage Matrix")

    coverage_df = pd.DataFrame(
        [
            {
                "Requirement": row.get("requirement_code"),
                "Business Area": row.get("business_area"),
                "Process": row.get("process_name"),
                "Requirement Text": row.get("requirement_text"),
                "Best Scope Item": row.get("best_scope_item_code"),
                "Best Scope Item Title": row.get("best_scope_item_title"),
                "Best Score": row.get("best_score"),
                "Match Count": row.get("match_count"),
                "Coverage Status": row.get("coverage_status"),
                "Recommended Action": row.get("recommended_action"),
            }
            for row in coverage_rows
        ]
    )

    status_filter = st.multiselect(
        "Filter by coverage status",
        options=["COVERED", "PARTIALLY_COVERED", "WEAK", "UNCOVERED"],
        default=["COVERED", "PARTIALLY_COVERED", "WEAK", "UNCOVERED"],
    )

    filtered_df = coverage_df[coverage_df["Coverage Status"].isin(status_filter)]

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        label="Download Coverage Matrix CSV",
        data=coverage_df.to_csv(index=False).encode("utf-8"),
        file_name="requirement_coverage_matrix.csv",
        mime="text/csv",
    )

with tab_business_area:
    st.subheader("Coverage by Business Area")

    area_df = pd.DataFrame(summary["business_area_summary"])

    st.dataframe(
        area_df,
        use_container_width=True,
        hide_index=True,
    )

with tab_gaps:
    st.subheader("Weak or Uncovered Requirements")

    gap_rows = [
        row
        for row in coverage_rows
        if row.get("coverage_status") in ["WEAK", "UNCOVERED"]
    ]

    if gap_rows:
        gap_df = pd.DataFrame(
            [
                {
                    "Requirement": row.get("requirement_code"),
                    "Business Area": row.get("business_area"),
                    "Process": row.get("process_name"),
                    "Requirement Text": row.get("requirement_text"),
                    "Best Scope Item": row.get("best_scope_item_code"),
                    "Best Score": row.get("best_score"),
                    "Status": row.get("coverage_status"),
                    "Reason": row.get("coverage_reason"),
                    "Recommended Action": row.get("recommended_action"),
                }
                for row in gap_rows
            ]
        )

        st.dataframe(
            gap_df,
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("No weak or uncovered requirements found.")

with tab_details:
    st.subheader("Requirement-Level Evidence")

    requirement_options = {
        f"{row.get('requirement_code')} | {row.get('coverage_status')} | {row.get('process_name') or row.get('requirement_text')[:80]}": row
        for row in coverage_rows
    }

    selected_requirement_label = st.selectbox(
        "Select requirement",
        options=list(requirement_options.keys()),
    )

    selected_row = requirement_options[selected_requirement_label]

    st.markdown("### Requirement")
    st.write(selected_row.get("requirement_text"))

    detail_col1, detail_col2, detail_col3 = st.columns(3)

    detail_col1.metric("Coverage Status", selected_row.get("coverage_status"))
    detail_col2.metric("Best Score", selected_row.get("best_score"))
    detail_col3.metric("Match Count", selected_row.get("match_count"))

    st.markdown("### Coverage Reason")
    st.write(selected_row.get("coverage_reason"))

    st.markdown("### Recommended Action")
    st.write(selected_row.get("recommended_action"))

    st.markdown("### Supporting Scope Items")

    supporting = selected_row.get("supporting_scope_items") or []

    if supporting:
        st.dataframe(
            pd.DataFrame(supporting),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No supporting Scope Items found.")

st.divider()

st.subheader("Save Coverage Snapshot")

if st.button("Save Coverage Analysis to Supabase", type="primary"):
    try:
        repo.save_coverage_snapshots(
            extraction_session_id=extraction_session_id,
            coverage_rows=coverage_rows,
        )

        st.success("Coverage analysis snapshot saved.")

    except Exception as exc:
        st.error("Failed to save coverage snapshot.")
        st.exception(exc)
