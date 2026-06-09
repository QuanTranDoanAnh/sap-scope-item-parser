import pandas as pd
import streamlit as st

from repositories.requirement_repository import RequirementRepository
from repositories.recommendation_repository import RecommendationRepository
from repositories.background_job_repository import BackgroundJobRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.requirement_scope_matching_service import RequirementScopeMatchingService
from utils.project_context import require_active_project, show_active_project_banner

st.set_page_config(
    page_title="Requirement to Scope Matching",
    page_icon="🎯",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

st.title("🎯 Requirement-to-Scope Matching")

show_active_project_banner()
project_id = require_active_project()

if "req_scope_match_result" not in st.session_state:
    st.session_state["req_scope_match_result"] = None

if "req_scope_aggregated_candidates" not in st.session_state:
    st.session_state["req_scope_aggregated_candidates"] = []

if "req_scope_requirement_matches" not in st.session_state:
    st.session_state["req_scope_requirement_matches"] = []

if "req_scope_selected_extraction_session_id" not in st.session_state:
    st.session_state["req_scope_selected_extraction_session_id"] = None


requirement_repo = RequirementRepository()
recommendation_repo = RecommendationRepository()

sessions = requirement_repo.list_extraction_sessions_by_project(
    project_id=project_id,
    limit=100,
)

if not sessions:
    st.warning(
        "No requirement extraction sessions found. Please run Requirement Extraction first."
    )
    st.stop()

session_options = {
    f"{s.get('session_name') or 'Unnamed'} | {s.get('extraction_method')} | {s.get('created_at')} | {s['id']}": s[
        "id"
    ]
    for s in sessions
}

selected_session_label = st.selectbox(
    "Select requirement extraction session",
    options=list(session_options.keys()),
)

extraction_session_id = session_options[selected_session_label]
st.session_state["req_scope_selected_extraction_session_id"] = extraction_session_id

extraction_session = requirement_repo.get_extraction_session(extraction_session_id)
requirements = requirement_repo.list_confirmed_or_pending_requirements(
    extraction_session_id
)

if not extraction_session:
    st.error("Could not load extraction session.")
    st.stop()

st.subheader("Extraction Session")

col1, col2, col3 = st.columns(3)

col1.metric("Session", extraction_session.get("session_name"))
col2.metric("Method", extraction_session.get("extraction_method"))
col3.metric("Requirements", len(requirements))

with st.expander("Preview extracted requirements"):
    if requirements:
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "ID": r.get("id"),
                        "Code": r.get("requirement_code"),
                        "Business Area": r.get("business_area"),
                        "Process": r.get("process_name"),
                        "Requirement": r.get("requirement_text"),
                        "Status": r.get("review_status"),
                    }
                    for r in requirements
                ]
            ),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No confirmed or pending requirements found.")

st.divider()

st.subheader("Matching Settings")

run_mode = st.radio(
    "Run mode",
    options=["Run now", "Create background job"],
    horizontal=True,
)

settings_col1, settings_col2, settings_col3, settings_col4 = st.columns(4)

with settings_col1:
    semantic_match_count = st.slider(
        "Semantic chunks per requirement",
        min_value=10,
        max_value=100,
        value=30,
        step=10,
    )

with settings_col2:
    top_scope_items_per_requirement = st.slider(
        "Top Scope Items per requirement",
        min_value=3,
        max_value=30,
        value=10,
        step=1,
    )

with settings_col3:
    max_final_scope_items = st.slider(
        "Maximum final Scope Items",
        min_value=20,
        max_value=200,
        value=100,
        step=10,
    )

with settings_col4:
    generate_explanations = st.checkbox(
        "Generate LLM explanations",
        value=False,
        help="Keep off for large RFP matching. Generate explanations later for shortlisted items.",
    )
if run_mode == "Create background job":
    if st.button("Create Background Matching Job", type="primary"):
        try:
            job_repo = BackgroundJobRepository()

            job_id = job_repo.create_job(
                job_type="REQUIREMENT_TO_SCOPE_MATCHING",
                input_payload={
                    "extraction_session_id": extraction_session_id,
                    "recommendation_session_name": f"Background Scope Recommendation from {extraction_session.get('session_name')}",
                    "semantic_match_count": semantic_match_count,
                    "top_scope_items_per_requirement": top_scope_items_per_requirement,
                    "max_final_scope_items": max_final_scope_items,
                    "generate_explanations": generate_explanations,
                    "created_by": "",
                },
                created_by="",
                project_id=project_id,
            )

            st.success(f"Background job created. Job ID: {job_id}")
            st.info("Open the Background Jobs page to run or monitor this job.")
            st.stop()

        except Exception as exc:
            st.error("Failed to create background job.")
            st.exception(exc)

if run_mode == "Run now":
    if st.button("Run Requirement-to-Scope Matching", type="primary"):
        if not requirements:
            st.error("No requirements available for matching.")
            st.stop()

        service = None

        try:
            service = RequirementScopeMatchingService()

            with st.spinner("Matching extracted requirements to SAP Scope Items..."):
                result = service.match_requirements_to_scope_items(
                    requirements=requirements,
                    semantic_match_count=semantic_match_count,
                    top_scope_items_per_requirement=top_scope_items_per_requirement,
                    max_final_scope_items=max_final_scope_items,
                    generate_explanations=generate_explanations,
                )

            requirement_level_matches = result.get("requirement_level_matches", [])
            aggregated_candidates = result.get("aggregated_candidates", [])

            st.session_state["req_scope_match_result"] = result
            st.session_state["req_scope_requirement_matches"] = (
                requirement_level_matches
            )
            st.session_state["req_scope_aggregated_candidates"] = aggregated_candidates

            st.success(
                f"Matching completed. "
                f"{len(requirement_level_matches)} requirement-level matches, "
                f"{len(aggregated_candidates)} aggregated Scope Item candidates."
            )

        except Exception as exc:
            st.error("Requirement-to-Scope matching failed.")
            st.exception(exc)

        finally:
            if service:
                service.close()


requirement_level_matches = st.session_state.get("req_scope_requirement_matches", [])
aggregated_candidates = st.session_state.get("req_scope_aggregated_candidates", [])

if aggregated_candidates:
    st.divider()
    st.subheader("Aggregated Scope Item Recommendations")

    candidate_df = pd.DataFrame(
        [
            {
                "Scope Item": c.get("Scope Item ID"),
                "Title": c.get("Title"),
                "Final Score": c.get("Final Score"),
                "Matched Requirements": c.get("Matched Requirement Count"),
                "Best Req Score": c.get("Best Requirement Score"),
                "Avg Req Score": c.get("Average Requirement Score"),
                "Semantic": c.get("Semantic Score"),
                "Lexical": c.get("Lexical Score"),
                "Graph": c.get("Graph Score"),
                "Rule Boost": c.get("Rule Boost"),
                "Matched Intents": ", ".join(c.get("Matched Intents") or []),
            }
            for c in aggregated_candidates
        ]
    )

    st.dataframe(
        candidate_df,
        use_container_width=True,
        hide_index=True,
    )

    st.divider()
    st.subheader("Requirement-Level Matches")

    with st.expander("Show requirement-level matching details"):
        match_df = pd.DataFrame(
            [
                {
                    "Requirement": m.get("requirement_code"),
                    "Business Area": m.get("business_area"),
                    "Requirement Text": m.get("requirement_text"),
                    "Scope Item": m.get("scope_item_code"),
                    "Title": m.get("title"),
                    "Final Score": m.get("final_score"),
                    "Evidence": m.get("best_evidence"),
                }
                for m in requirement_level_matches
            ]
        )

        st.dataframe(
            match_df,
            use_container_width=True,
            hide_index=True,
        )

    st.divider()
    st.subheader("Save as Recommendation Session")

    session_name = st.text_input(
        "Recommendation session name",
        value=f"Scope Recommendation from {extraction_session.get('session_name') or 'Requirement Extraction'}",
    )

    created_by = st.text_input(
        "Created by",
        value="",
    )

    save_col1, save_col2 = st.columns(2)

    with save_col1:
        if st.button("Save Aggregated Scope Recommendations", type="primary"):
            try:
                with st.spinner("Saving recommendation session and candidates..."):
                    recommendation_session_id = (
                        recommendation_repo.create_session_with_candidates(
                            session_name=session_name,
                            requirement_text=extraction_session.get("raw_text") or "",
                            semantic_match_count=semantic_match_count,
                            top_scope_items=max_final_scope_items,
                            candidates=aggregated_candidates,
                            created_by=created_by or None,
                            project_id=project_id,
                        )
                    )

                    requirement_repo.delete_requirement_scope_matches(
                        extraction_session_id=extraction_session_id,
                    )

                    requirement_repo.insert_requirement_scope_matches(
                        extraction_session_id=extraction_session_id,
                        matches=requirement_level_matches,
                        recommendation_session_id=recommendation_session_id,
                    )

                st.success(
                    f"Saved recommendation session. Session ID: {recommendation_session_id}"
                )

            except Exception as exc:
                st.error("Failed to save recommendation session.")
                st.exception(exc)

    with save_col2:
        st.download_button(
            label="Download Aggregated Candidates CSV",
            data=candidate_df.to_csv(index=False).encode("utf-8"),
            file_name="aggregated_scope_item_recommendations.csv",
            mime="text/csv",
        )

    st.divider()
    st.subheader("Candidate Details")

    for rank, candidate in enumerate(aggregated_candidates, start=1):
        with st.expander(
            f"#{rank} | {candidate.get('Scope Item ID')} | {candidate.get('Title')} | "
            f"Score: {candidate.get('Final Score')} | "
            f"Reqs: {candidate.get('Matched Requirement Count')}"
        ):
            st.markdown("### Best Evidence")
            st.write(candidate.get("Best Evidence") or "")

            st.markdown("### Supporting Requirements")
            supporting = candidate.get("Supporting Segments") or []

            if supporting:
                st.dataframe(
                    pd.DataFrame(supporting),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.write("No supporting requirements found.")

            st.markdown("### Graph Context")
            graph = candidate.get("Graph Context") or {}

            st.write("Roles:", graph.get("roles") or [])
            st.write("Apps:", graph.get("apps") or [])
            st.write("Master Data:", graph.get("master_data") or [])
            st.write("Integration Signals:", graph.get("integration_signals") or [])

else:
    st.info("Run Requirement-to-Scope Matching to generate aggregated recommendations.")
