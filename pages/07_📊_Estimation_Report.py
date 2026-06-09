import pandas as pd
import streamlit as st

from repositories.recommendation_repository import RecommendationRepository
from repositories.rule_repository import RuleRepository
from repositories.estimation_repository import EstimationRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.session_estimation_service import (
    estimate_session_candidates,
    summarize_effort_by_workstream,
    summarize_effort_by_phase,
)
from services.session_export_service import (
    build_estimation_excel_bytes,
    build_dda_style_summary_text,
)


st.set_page_config(
    page_title="Estimation Report",
    page_icon="📊",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

st.title("📊 Estimation Report")

recommendation_repo = RecommendationRepository()
estimation_repo = EstimationRepository()
rule_repo = RuleRepository()
active_rule_set = rule_repo.get_active_rule_set()
effort_profiles = rule_repo.get_effort_profile_map(
    active_rule_set["id"] if active_rule_set else None
)

if active_rule_set:
    st.caption(f"Using active rule set: {active_rule_set.get('rule_set_name')}")

sessions = recommendation_repo.list_sessions(limit=100)

if not sessions:
    st.warning("No recommendation sessions found.")
    st.stop()

session_options = {
    f"{s.get('session_name') or 'Unnamed'} | {s.get('status')} | {s['created_at']} | {s['id']}": s[
        "id"
    ]
    for s in sessions
}

selected_label = st.selectbox(
    "Select reviewed recommendation session",
    options=list(session_options.keys()),
)

session_id = session_options[selected_label]

session = recommendation_repo.get_session(session_id)
candidates = recommendation_repo.list_candidates(session_id)

if not session:
    st.error("Session could not be loaded.")
    st.stop()

accepted_or_optional = [
    candidate
    for candidate in candidates
    if candidate.get("review_status") in ["ACCEPTED", "OPTIONAL"]
]

st.subheader("Session Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Status", session.get("status"))
col2.metric("Total Candidates", len(candidates))
col3.metric("Accepted / Optional", len(accepted_or_optional))
col4.metric(
    "Rejected",
    len([c for c in candidates if c.get("review_status") == "REJECTED"]),
)

with st.expander("Requirement Text"):
    st.write(session.get("requirement_text"))

if not accepted_or_optional:
    st.warning(
        "No ACCEPTED or OPTIONAL Scope Items found. Please review candidates first."
    )
    st.stop()

estimates = estimate_session_candidates(
    candidates,
    effort_profiles=effort_profiles,
)
workstream_summary = summarize_effort_by_workstream(estimates)
phase_summary = summarize_effort_by_phase(estimates)

st.divider()

st.subheader("Effort Summary")

phase_col1, phase_col2, phase_col3, phase_col4, phase_col5 = st.columns(5)

phase_col1.metric("Explore", phase_summary["Explore"])
phase_col2.metric("Realize", phase_summary["Realize"])
phase_col3.metric("Test", phase_summary["Test"])
phase_col4.metric("Deploy", phase_summary["Deploy"])
phase_col5.metric("Total", phase_summary["Total"])

st.divider()

tab_scope, tab_workstream, tab_phase, tab_dda = st.tabs(
    [
        "Scope Item Estimates",
        "Workstream Summary",
        "Phase Summary",
        "DDA-style Summary",
    ]
)

with tab_scope:
    estimates_df = pd.DataFrame(estimates)
    st.dataframe(estimates_df, use_container_width=True, hide_index=True)

with tab_workstream:
    workstream_df = pd.DataFrame(workstream_summary)
    st.dataframe(workstream_df, use_container_width=True, hide_index=True)

with tab_phase:
    phase_df = pd.DataFrame(
        [{"phase": key, "effort": value} for key, value in phase_summary.items()]
    )
    st.dataframe(phase_df, use_container_width=True, hide_index=True)

with tab_dda:
    dda_text = build_dda_style_summary_text(
        session=session,
        estimates=estimates,
        workstream_summary=workstream_summary,
        phase_summary=phase_summary,
    )

    st.text_area(
        "DDA-style summary text",
        value=dda_text,
        height=500,
    )

st.divider()

st.subheader("Save and Export")

col_save, col_excel, col_mark = st.columns(3)

with col_save:
    if st.button("Save Estimation Snapshot", type="primary"):
        try:
            estimation_repo.save_estimation_snapshots(
                session_id=session_id,
                estimates=estimates,
            )
            st.success("Estimation snapshot saved to Supabase.")
        except Exception as exc:
            st.error("Failed to save estimation snapshot.")
            st.exception(exc)

with col_excel:
    excel_bytes = build_estimation_excel_bytes(
        session=session,
        candidates=candidates,
        estimates=estimates,
        workstream_summary=workstream_summary,
        phase_summary=phase_summary,
    )

    st.download_button(
        label="Download Estimation Excel",
        data=excel_bytes,
        file_name="sap_scope_estimation_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

with col_mark:
    if st.button("Mark Session as Estimated"):
        try:
            recommendation_repo.update_session_status(session_id, "ESTIMATED")
            st.success("Session marked as ESTIMATED.")
        except Exception as exc:
            st.error("Failed to update session status.")
            st.exception(exc)
