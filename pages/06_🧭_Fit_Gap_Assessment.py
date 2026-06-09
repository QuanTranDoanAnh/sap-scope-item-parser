import pandas as pd
import streamlit as st

from repositories.requirement_repository import RequirementRepository
from repositories.rule_repository import RuleRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.requirement_coverage_service import (
    analyze_requirement_coverage,
    summarize_coverage,
)
from services.requirement_fit_gap_service import (
    classify_fit_gap_for_coverage_rows,
    summarize_fit_gap,
)
from utils.project_context import require_active_project, show_active_project_banner

st.set_page_config(
    page_title="Fit-Gap Assessment",
    page_icon="🧭",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

st.title("🧭 Fit-to-Standard / Fit-Gap Assessment")

show_active_project_banner()
project_id = require_active_project()

repo = RequirementRepository()
rule_repo = RuleRepository()
active_rule_set = rule_repo.get_active_rule_set()

coverage_thresholds = rule_repo.get_coverage_thresholds(
    active_rule_set["id"] if active_rule_set else None
)

keyword_rules = rule_repo.get_keywords_by_category(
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
col2.metric("Requirements", len(requirements))
col3.metric("Requirement-Scope Matches", len(matches))

if not requirements:
    st.warning("No extracted requirements found for this session.")
    st.stop()

if not matches:
    st.warning(
        "No requirement-to-scope matches found. Run Requirement-to-Scope Matching first."
    )
    st.stop()

coverage_rows = analyze_requirement_coverage(
    requirements=requirements,
    matches=matches,
    thresholds=coverage_thresholds,
)

coverage_summary = summarize_coverage(coverage_rows)

fit_gap_rows = classify_fit_gap_for_coverage_rows(
    coverage_rows,
    keyword_rules=keyword_rules,
)
fit_gap_summary = summarize_fit_gap(fit_gap_rows)

st.divider()

st.subheader("Fit-Gap Summary")

s1, s2, s3, s4, s5, s6 = st.columns(6)

status_counts = fit_gap_summary["status_counts"]
risk_counts = fit_gap_summary["risk_counts"]

s1.metric("Total", fit_gap_summary["total_requirements"])
s2.metric("Fit to Standard", status_counts["FIT_TO_STANDARD"])
s3.metric("Config Required", status_counts["CONFIGURATION_REQUIRED"])
s4.metric("Integration Required", status_counts["INTEGRATION_REQUIRED"])
s5.metric("Extension Required", status_counts["EXTENSION_REQUIRED"])
s6.metric(
    "Manual / Uncovered", status_counts["MANUAL_REVIEW"] + status_counts["UNCOVERED"]
)

r1, r2, r3, r4 = st.columns(4)

r1.metric("Fit Standard Rate", f"{fit_gap_summary['fit_standard_rate'] * 100:.1f}%")
r2.metric(
    "Std + Config Rate", f"{fit_gap_summary['standard_or_config_rate'] * 100:.1f}%"
)
r3.metric("Medium Risk", risk_counts["MEDIUM"])
r4.metric("High Risk", risk_counts["HIGH"])
if active_rule_set:
    st.caption(f"Using active rule set: {active_rule_set.get('rule_set_name')}")

st.divider()

tab_matrix, tab_business_area, tab_risk, tab_details, tab_export = st.tabs(
    [
        "Fit-Gap Matrix",
        "Business Area Summary",
        "Risk View",
        "Requirement Details",
        "Export",
    ]
)

with tab_matrix:
    st.subheader("Fit-Gap Matrix")

    matrix_df = pd.DataFrame(
        [
            {
                "Requirement": row.get("requirement_code"),
                "Business Area": row.get("business_area"),
                "Process": row.get("process_name"),
                "Requirement Text": row.get("requirement_text"),
                "Best Scope Item": row.get("best_scope_item_code"),
                "Best Scope Item Title": row.get("best_scope_item_title"),
                "Best Score": row.get("best_score"),
                "Coverage": row.get("coverage_status"),
                "Fit-Gap Status": row.get("fit_gap_status"),
                "Complexity": row.get("complexity_signal"),
                "Risk": row.get("risk_level"),
                "Recommended Action": row.get("recommended_action"),
            }
            for row in fit_gap_rows
        ]
    )

    status_filter = st.multiselect(
        "Filter by Fit-Gap Status",
        options=[
            "FIT_TO_STANDARD",
            "CONFIGURATION_REQUIRED",
            "INTEGRATION_REQUIRED",
            "EXTENSION_REQUIRED",
            "MANUAL_REVIEW",
            "UNCOVERED",
        ],
        default=[
            "FIT_TO_STANDARD",
            "CONFIGURATION_REQUIRED",
            "INTEGRATION_REQUIRED",
            "EXTENSION_REQUIRED",
            "MANUAL_REVIEW",
            "UNCOVERED",
        ],
    )

    risk_filter = st.multiselect(
        "Filter by Risk",
        options=["LOW", "MEDIUM", "HIGH"],
        default=["LOW", "MEDIUM", "HIGH"],
    )

    filtered_df = matrix_df[
        matrix_df["Fit-Gap Status"].isin(status_filter)
        & matrix_df["Risk"].isin(risk_filter)
    ]

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True,
    )

with tab_business_area:
    st.subheader("Fit-Gap by Business Area")

    area_df = pd.DataFrame(fit_gap_summary["business_area_summary"])

    st.dataframe(
        area_df,
        use_container_width=True,
        hide_index=True,
    )

with tab_risk:
    st.subheader("Risk View")

    risk_df = matrix_df[matrix_df["Risk"].isin(["MEDIUM", "HIGH"])].sort_values(
        ["Risk", "Best Score"], ascending=[False, True]
    )

    if risk_df.empty:
        st.success("No medium or high risk requirements found.")
    else:
        st.dataframe(
            risk_df,
            use_container_width=True,
            hide_index=True,
        )

with tab_details:
    st.subheader("Requirement Fit-Gap Details")

    requirement_options = {
        f"{row.get('requirement_code')} | {row.get('fit_gap_status')} | {row.get('process_name') or row.get('requirement_text')[:80]}": row
        for row in fit_gap_rows
    }

    selected_requirement_label = st.selectbox(
        "Select requirement",
        options=list(requirement_options.keys()),
    )

    selected_row = requirement_options[selected_requirement_label]

    st.markdown("### Requirement")
    st.write(selected_row.get("requirement_text"))

    d1, d2, d3, d4 = st.columns(4)

    d1.metric("Coverage", selected_row.get("coverage_status"))
    d2.metric("Fit-Gap", selected_row.get("fit_gap_status"))
    d3.metric("Risk", selected_row.get("risk_level"))
    d4.metric("Best Score", selected_row.get("best_score"))

    st.markdown("### Best Scope Item")
    st.write(
        f"{selected_row.get('best_scope_item_code')} - "
        f"{selected_row.get('best_scope_item_title')}"
    )

    st.markdown("### Fit-Gap Reason")
    st.write(selected_row.get("fit_gap_reason"))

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

with tab_export:
    st.subheader("Export Fit-Gap Assessment")

    st.download_button(
        label="Download Fit-Gap Matrix CSV",
        data=matrix_df.to_csv(index=False).encode("utf-8"),
        file_name="fit_gap_matrix.csv",
        mime="text/csv",
    )

    area_df = pd.DataFrame(fit_gap_summary["business_area_summary"])

    st.download_button(
        label="Download Business Area Summary CSV",
        data=area_df.to_csv(index=False).encode("utf-8"),
        file_name="fit_gap_business_area_summary.csv",
        mime="text/csv",
    )

st.divider()

st.subheader("Save Fit-Gap Snapshot")

if st.button("Save Fit-Gap Assessment to Supabase", type="primary"):
    try:
        repo.save_fit_gap_snapshots(
            extraction_session_id=extraction_session_id,
            fit_gap_rows=fit_gap_rows,
        )

        st.success("Fit-Gap assessment snapshot saved.")

    except Exception as exc:
        st.error("Failed to save Fit-Gap snapshot.")
        st.exception(exc)
