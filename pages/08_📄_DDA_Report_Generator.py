import pandas as pd
import streamlit as st

from repositories.requirement_repository import RequirementRepository
from repositories.recommendation_repository import RecommendationRepository
from repositories.rule_repository import RuleRepository
from repositories.report_template_repository import ReportTemplateRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from utils.project_context import require_active_project, show_active_project_banner

from services.requirement_coverage_service import (
    analyze_requirement_coverage,
    summarize_coverage,
)
from services.requirement_fit_gap_service import (
    classify_fit_gap_for_coverage_rows,
    summarize_fit_gap,
)
from services.session_estimation_service import (
    estimate_session_candidates,
    summarize_effort_by_workstream,
    summarize_effort_by_phase,
)
from services.dda_report_service import build_dda_report_docx_bytes


st.set_page_config(
    page_title="DDA Report Generator",
    page_icon="📄",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

st.title("📄 DDA-style Report Generator")

show_active_project_banner()
project_id = require_active_project()

requirement_repo = RequirementRepository()
recommendation_repo = RecommendationRepository()
rule_repo = RuleRepository()

report_template_repo = ReportTemplateRepository()
active_report_template = report_template_repo.get_active_template_with_sections()

template_name = active_report_template.get("template", {}).get("template_name")

if template_name:
    st.caption(f"Using active report template: {template_name}")

active_rule_set = rule_repo.get_active_rule_set()

if active_rule_set:
    st.caption(f"Using active rule set: {active_rule_set.get('rule_set_name')}")

coverage_thresholds = rule_repo.get_coverage_thresholds(
    active_rule_set["id"] if active_rule_set else None
)

keyword_rules = rule_repo.get_keywords_by_category(
    active_rule_set["id"] if active_rule_set else None
)

effort_profiles = rule_repo.get_effort_profile_map(
    active_rule_set["id"] if active_rule_set else None
)

st.subheader("Select Source Sessions")

extraction_sessions = requirement_repo.list_extraction_sessions_by_project(
    project_id=project_id, limit=100
)
recommendation_sessions = recommendation_repo.list_sessions_by_project(
    project_id=project_id, limit=100
)

if not extraction_sessions:
    st.warning("No requirement extraction sessions found.")
    st.stop()

if not recommendation_sessions:
    st.warning("No recommendation sessions found.")
    st.stop()

extraction_options = {
    f"{s.get('session_name') or 'Unnamed'} | {s.get('created_at')} | {s['id']}": s["id"]
    for s in extraction_sessions
}

recommendation_options = {
    f"{s.get('session_name') or 'Unnamed'} | {s.get('status')} | {s.get('created_at')} | {s['id']}": s[
        "id"
    ]
    for s in recommendation_sessions
}

selected_extraction_label = st.selectbox(
    "Requirement extraction session",
    options=list(extraction_options.keys()),
)

selected_recommendation_label = st.selectbox(
    "Recommendation session",
    options=list(recommendation_options.keys()),
)

extraction_session_id = extraction_options[selected_extraction_label]
recommendation_session_id = recommendation_options[selected_recommendation_label]

extraction_session = requirement_repo.get_extraction_session(extraction_session_id)
recommendation_session = recommendation_repo.get_session(recommendation_session_id)

requirements = requirement_repo.list_all_requirements(extraction_session_id)
matches = requirement_repo.list_requirement_scope_matches(extraction_session_id)
recommendation_candidates = recommendation_repo.list_candidates(
    recommendation_session_id
)

if not extraction_session:
    st.error("Could not load extraction session.")
    st.stop()

if not recommendation_session:
    st.error("Could not load recommendation session.")
    st.stop()

if not requirements:
    st.error("No extracted requirements found.")
    st.stop()

if not matches:
    st.error(
        "No requirement-to-scope matches found. Run Requirement-to-Scope Matching first."
    )
    st.stop()

if not recommendation_candidates:
    st.error("No recommendation candidates found.")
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

estimates = estimate_session_candidates(
    recommendation_candidates,
    effort_profiles=effort_profiles,
)

workstream_summary = summarize_effort_by_workstream(estimates)
phase_summary = summarize_effort_by_phase(estimates)

st.divider()

st.subheader("Report Preview")

p1, p2, p3, p4, p5 = st.columns(5)

p1.metric("Requirements", coverage_summary["total_requirements"])
p2.metric("Coverage Rate", f"{coverage_summary['coverage_rate'] * 100:.1f}%")
p3.metric("Fit to Standard", fit_gap_summary["status_counts"]["FIT_TO_STANDARD"])
p4.metric("High Risk", fit_gap_summary["risk_counts"]["HIGH"])
p5.metric("Total Effort", phase_summary.get("Total", 0))

tab_scope, tab_coverage, tab_fit_gap, tab_effort = st.tabs(
    [
        "Scope Items",
        "Coverage",
        "Fit-Gap",
        "Effort",
    ]
)

with tab_scope:
    scope_df = pd.DataFrame(
        [
            {
                "Scope Item": c.get("scope_item_code"),
                "Title": c.get("title"),
                "Status": c.get("review_status"),
                "Score": c.get("final_score"),
                "Matched Intents": c.get("matched_intents"),
                "Comment": c.get("consultant_comment"),
            }
            for c in recommendation_candidates
        ]
    )

    st.dataframe(scope_df, use_container_width=True, hide_index=True)

with tab_coverage:
    coverage_df = pd.DataFrame(
        [
            {
                "Requirement": row.get("requirement_code"),
                "Business Area": row.get("business_area"),
                "Requirement Text": row.get("requirement_text"),
                "Best Scope Item": row.get("best_scope_item_code"),
                "Best Score": row.get("best_score"),
                "Coverage": row.get("coverage_status"),
                "Recommended Action": row.get("recommended_action"),
            }
            for row in coverage_rows
        ]
    )

    st.dataframe(coverage_df, use_container_width=True, hide_index=True)

with tab_fit_gap:
    fit_gap_df = pd.DataFrame(
        [
            {
                "Requirement": row.get("requirement_code"),
                "Business Area": row.get("business_area"),
                "Requirement Text": row.get("requirement_text"),
                "Fit-Gap": row.get("fit_gap_status"),
                "Risk": row.get("risk_level"),
                "Reason": row.get("fit_gap_reason"),
                "Recommended Action": row.get("recommended_action"),
            }
            for row in fit_gap_rows
        ]
    )

    st.dataframe(fit_gap_df, use_container_width=True, hide_index=True)

with tab_effort:
    estimates_df = pd.DataFrame(estimates)
    workstream_df = pd.DataFrame(workstream_summary)
    phase_df = pd.DataFrame(
        [{"phase": key, "effort": value} for key, value in phase_summary.items()]
    )

    st.markdown("### Scope Item Estimates")
    st.dataframe(estimates_df, use_container_width=True, hide_index=True)

    st.markdown("### Workstream Summary")
    st.dataframe(workstream_df, use_container_width=True, hide_index=True)

    st.markdown("### Phase Summary")
    st.dataframe(phase_df, use_container_width=True, hide_index=True)

st.divider()

st.subheader("Generate Report")

file_name = st.text_input(
    "Report file name",
    value="sap_scope_fit_gap_assessment_report.docx",
)

if st.button("Generate DOCX Report", type="primary"):
    try:
        with st.spinner("Generating DOCX report..."):
            docx_bytes = build_dda_report_docx_bytes(
                extraction_session=extraction_session,
                recommendation_session=recommendation_session,
                coverage_summary=coverage_summary,
                fit_gap_summary=fit_gap_summary,
                coverage_rows=coverage_rows,
                fit_gap_rows=fit_gap_rows,
                recommendation_candidates=recommendation_candidates,
                estimates=estimates,
                workstream_summary=workstream_summary,
                phase_summary=phase_summary,
                report_template=active_report_template,
            )

        st.success("DOCX report generated.")

        st.download_button(
            label="Download DOCX Report",
            data=docx_bytes,
            file_name=file_name if file_name.endswith(".docx") else f"{file_name}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    except Exception as exc:
        st.error("Failed to generate DOCX report.")
        st.exception(exc)
