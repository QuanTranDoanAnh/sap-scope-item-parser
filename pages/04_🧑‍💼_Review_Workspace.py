import pandas as pd
import streamlit as st

from repositories.recommendation_repository import RecommendationRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar
from utils.project_context import require_active_project, show_active_project_banner


def estimate_candidate_default_effort(candidate: dict) -> dict:
    """
    Returns default complexity and effort range for consultant review.
    Effort unit = consultant-days.

    This is an MVP heuristic. Later it can be replaced by the full
    session_estimation_service logic.
    """

    final_score = float(candidate.get("final_score") or 0)
    semantic_score = float(candidate.get("semantic_score") or 0)
    lexical_score = float(candidate.get("lexical_score") or 0)
    graph_score = float(candidate.get("graph_score") or 0)

    title = (candidate.get("title") or "").lower()
    evidence = (candidate.get("best_evidence") or "").lower()
    matched_intents = (candidate.get("matched_intents") or "").lower()

    complexity_points = 0

    if final_score >= 0.75:
        complexity_points += 1

    if semantic_score >= 0.65:
        complexity_points += 1

    if lexical_score >= 0.70:
        complexity_points += 1

    if graph_score >= 0.30:
        complexity_points += 1

    if any(
        token in f"{title} {evidence} {matched_intents}"
        for token in [
            "intercompany",
            "integration",
            "idoc",
            "workflow",
            "approval",
            "accounts payable",
            "accounts receivable",
            "journal",
            "billing",
            "invoice",
        ]
    ):
        complexity_points += 2

    if complexity_points <= 1:
        complexity = "Simple"
        effort_mid = 7.0
    elif complexity_points <= 3:
        complexity = "Medium"
        effort_mid = 14.0
    else:
        complexity = "Complex"
        effort_mid = 22.0

    return {
        "complexity": complexity,
        "effort_low": round(effort_mid * 0.8, 1),
        "effort_high": round(effort_mid * 1.2, 1),
        "effort_mid": effort_mid,
    }


st.set_page_config(
    page_title="Review Workspace",
    page_icon="🧑‍💼",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

st.title("🧑‍💼 Consultant Review Workspace")

show_active_project_banner()
project_id = require_active_project()

repo = RecommendationRepository()

sessions = repo.list_sessions_by_project(project_id=project_id, limit=100)

if not sessions:
    st.warning(
        "No recommendation sessions found. Run GraphRAG Matching and save a session first."
    )
    st.stop()

session_options = {
    f"{s.get('session_name') or 'Unnamed'} | {s['created_at']} | {s['id']}": s["id"]
    for s in sessions
}

selected_label = st.selectbox(
    "Select recommendation session",
    options=list(session_options.keys()),
)

session_id = session_options[selected_label]

session = repo.get_session(session_id)
candidates = repo.list_candidates(session_id)

if not session:
    st.error("Selected session could not be loaded.")
    st.stop()

st.subheader("Requirement")

st.write(session.get("requirement_text"))

col1, col2, col3 = st.columns(3)
col1.metric("Session Status", session.get("status"))
col2.metric("Candidates", len(candidates))
col3.metric(
    "Accepted",
    len([c for c in candidates if c.get("review_status") == "ACCEPTED"]),
)

st.divider()

st.subheader("Recommendation Candidates")

summary_df = pd.DataFrame(
    [
        {
            "Candidate ID": c["id"],
            "Scope Item": c["scope_item_code"],
            "Title": c["title"],
            "Final Score": c["final_score"],
            "Semantic": c["semantic_score"],
            "Lexical": c["lexical_score"],
            "Graph": c["graph_score"],
            "Rule Boost": c["rule_boost"],
            "Review Status": c["review_status"],
            "Matched Intents": c["matched_intents"],
        }
        for c in candidates
    ]
)

st.dataframe(
    summary_df,
    use_container_width=True,
    hide_index=True,
)

st.divider()
st.subheader("Bulk Review Actions")

bulk_col1, bulk_col2, bulk_col3, bulk_col4 = st.columns(4)

with bulk_col1:
    if st.button("Accept All Pending"):
        try:
            repo.bulk_update_all_candidates_review_status(
                session_id=session_id,
                review_status="ACCEPTED",
                only_pending=True,
            )
            st.success("All pending candidates marked as ACCEPTED. Refreshing...")
            st.rerun()
        except Exception as exc:
            st.error("Failed to accept all pending candidates.")
            st.exception(exc)

with bulk_col2:
    if st.button("Mark All Pending as Optional"):
        try:
            repo.bulk_update_all_candidates_review_status(
                session_id=session_id,
                review_status="OPTIONAL",
                only_pending=True,
            )
            st.success("All pending candidates marked as OPTIONAL. Refreshing...")
            st.rerun()
        except Exception as exc:
            st.error("Failed to mark all pending candidates as optional.")
            st.exception(exc)

with bulk_col3:
    if st.button("Reject All Pending"):
        try:
            repo.bulk_update_all_candidates_review_status(
                session_id=session_id,
                review_status="REJECTED",
                only_pending=True,
            )
            st.success("All pending candidates marked as REJECTED. Refreshing...")
            st.rerun()
        except Exception as exc:
            st.error("Failed to reject all pending candidates.")
            st.exception(exc)

with bulk_col4:
    if st.button("Reset All to Pending"):
        try:
            repo.bulk_update_all_candidates_review_status(
                session_id=session_id,
                review_status="PENDING",
                only_pending=False,
            )
            st.success("All candidates reset to PENDING. Refreshing...")
            st.rerun()
        except Exception as exc:
            st.error("Failed to reset candidates.")
            st.exception(exc)

st.markdown("### Bulk Accept by Score")

score_threshold = st.slider(
    "Accept candidates with Final Score greater than or equal to",
    min_value=0.0,
    max_value=1.0,
    value=0.70,
    step=0.05,
)

eligible_candidates = [
    c for c in candidates if float(c.get("final_score") or 0) >= score_threshold
]

st.write(f"Eligible candidates: {len(eligible_candidates)}")

if st.button("Accept Candidates Above Threshold"):
    try:
        candidate_ids = [c["id"] for c in eligible_candidates]

        repo.bulk_update_candidates_review_status(
            session_id=session_id,
            candidate_ids=candidate_ids,
            review_status="ACCEPTED",
        )

        st.success(f"Accepted {len(candidate_ids)} candidates. Refreshing...")
        st.rerun()

    except Exception as exc:
        st.error("Failed to accept candidates above threshold.")
        st.exception(exc)

st.divider()

st.subheader("Review Candidate")

candidate_options = {
    f"{c['scope_item_code']} | {c['title']} | {c['review_status']}": c
    for c in candidates
}

selected_candidate_label = st.selectbox(
    "Select candidate to review",
    options=list(candidate_options.keys()),
)

candidate = candidate_options[selected_candidate_label]

st.markdown(
    f"""
    ### {candidate["scope_item_code"]} - {candidate["title"]}
    """
)

score_col1, score_col2, score_col3, score_col4 = st.columns(4)

score_col1.metric("Final Score", candidate.get("final_score"))
score_col2.metric("Semantic", candidate.get("semantic_score"))
score_col3.metric("Lexical", candidate.get("lexical_score"))
score_col4.metric("Graph", candidate.get("graph_score"))

tab_evidence, tab_graph, tab_review = st.tabs(
    ["Evidence", "Graph Context", "Consultant Review"]
)

with tab_evidence:
    st.markdown("### Best Evidence")
    st.write(candidate.get("best_evidence") or "No evidence available.")

    st.markdown("### Supporting Requirements")

    supporting_segments = candidate.get("supporting_segments") or []

    if supporting_segments:
        st.dataframe(
            pd.DataFrame(supporting_segments),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.write("No supporting requirements captured.")

    st.markdown("### Source")
    st.write("Best Chunk Type:", candidate.get("best_chunk_type"))
    st.write("Source File:", candidate.get("source_file"))
    st.write("Document Type:", candidate.get("document_type"))
    st.write("Recall Source:", candidate.get("recall_source"))
    st.write("Matched Intents:", candidate.get("matched_intents"))

with tab_graph:
    graph_context = candidate.get("graph_context") or {}
    related_scope_items = candidate.get("related_scope_items") or []

    st.markdown("### Roles")
    st.write(graph_context.get("roles") or "No roles found.")

    st.markdown("### Apps")
    st.write(graph_context.get("apps") or "No apps found.")

    st.markdown("### Master Data")
    st.write(graph_context.get("master_data") or "No master data found.")

    st.markdown("### Integration Signals")
    st.write(
        graph_context.get("integration_signals") or "No integration signals found."
    )

    st.markdown("### Dependencies")
    st.write(graph_context.get("dependencies") or "No dependencies found.")

    st.markdown("### Related Scope Items")
    if related_scope_items:
        st.dataframe(
            pd.DataFrame(related_scope_items),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.write("No related Scope Items found.")

with tab_review:
    review_status = st.selectbox(
        "Review decision",
        options=["PENDING", "ACCEPTED", "REJECTED", "OPTIONAL"],
        index=["PENDING", "ACCEPTED", "REJECTED", "OPTIONAL"].index(
            candidate.get("review_status") or "PENDING"
        ),
    )

    # complexity_override = st.selectbox(
    #     "Complexity override",
    #     options=["", "Simple", "Medium", "Complex"],
    #     index=0,
    # )

    # effort_low_override = st.number_input(
    #     "Effort low override",
    #     min_value=0.0,
    #     value=float(candidate.get("effort_low_override") or 0.0),
    #     step=1.0,
    # )

    # effort_high_override = st.number_input(
    #     "Effort high override",
    #     min_value=0.0,
    #     value=float(candidate.get("effort_high_override") or 0.0),
    #     step=1.0,
    # )

    default_estimate = estimate_candidate_default_effort(candidate)

    existing_complexity = candidate.get("complexity_override")
    default_complexity = existing_complexity or default_estimate["complexity"]

    complexity_options = ["Simple", "Medium", "Complex"]

    complexity_override = st.selectbox(
        "Complexity",
        options=complexity_options,
        index=complexity_options.index(default_complexity)
        if default_complexity in complexity_options
        else 1,
        help="Defaulted by the app. Consultant can adjust it.",
    )

    default_effort_low = float(
        candidate.get("effort_low_override") or default_estimate["effort_low"]
    )

    default_effort_high = float(
        candidate.get("effort_high_override") or default_estimate["effort_high"]
    )

    effort_low_override = st.number_input(
        "Effort low estimate",
        min_value=0.0,
        value=default_effort_low,
        step=0.5,
        help="Defaulted by the app. Consultant can adjust it.",
    )

    effort_high_override = st.number_input(
        "Effort high estimate",
        min_value=0.0,
        value=default_effort_high,
        step=0.5,
        help="Defaulted by the app. Consultant can adjust it.",
    )

    st.caption(
        f"Default estimate: {default_estimate['complexity']} "
        f"({default_estimate['effort_low']}–{default_estimate['effort_high']} consultant-days)"
    )

    consultant_comment = st.text_area(
        "Consultant comment",
        value=candidate.get("consultant_comment") or "",
        height=100,
    )

    assumptions = st.text_area(
        "Assumptions",
        value=candidate.get("assumptions") or "",
        height=100,
    )

    exclusions = st.text_area(
        "Exclusions",
        value=candidate.get("exclusions") or "",
        height=100,
    )

    if st.button("Save Review Decision", type="primary"):
        try:
            repo.update_candidate_review(
                candidate_id=candidate["id"],
                review_status=review_status,
                consultant_comment=consultant_comment,
                assumptions=assumptions,
                exclusions=exclusions,
                complexity_override=complexity_override,
                effort_low_override=effort_low_override,
                effort_high_override=effort_high_override,
            )

            st.success("Review decision saved. Refresh the page to see updated status.")

        except Exception as exc:
            st.error("Failed to save review decision.")
            st.exception(exc)

st.divider()

st.subheader("Finalize Session")

status_col1, status_col2, status_col3 = st.columns(3)

with status_col1:
    if st.button("Mark as Draft"):
        repo.update_session_status(session_id, "DRAFT")
        st.success("Session marked as DRAFT.")

with status_col2:
    if st.button("Mark as Reviewed"):
        repo.update_session_status(session_id, "REVIEWED")
        st.success("Session marked as REVIEWED.")

with status_col3:
    if st.button("Mark as Final"):
        repo.update_session_status(session_id, "FINAL")
        st.success("Session marked as FINAL.")

st.divider()

st.subheader("Export Reviewed Scope List")

export_rows = []

for c in candidates:
    if c.get("review_status") in ["ACCEPTED", "OPTIONAL"]:
        export_rows.append(
            {
                "scope_item_code": c.get("scope_item_code"),
                "title": c.get("title"),
                "review_status": c.get("review_status"),
                "final_score": c.get("final_score"),
                "complexity_override": c.get("complexity_override"),
                "effort_low_override": c.get("effort_low_override"),
                "effort_high_override": c.get("effort_high_override"),
                "assumptions": c.get("assumptions"),
                "exclusions": c.get("exclusions"),
                "consultant_comment": c.get("consultant_comment"),
            }
        )

if export_rows:
    export_df = pd.DataFrame(export_rows)

    st.dataframe(
        export_df,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        label="Download Reviewed Scope List CSV",
        data=export_df.to_csv(index=False).encode("utf-8"),
        file_name="reviewed_scope_list.csv",
        mime="text/csv",
    )
else:
    st.info("No ACCEPTED or OPTIONAL Scope Items yet.")
