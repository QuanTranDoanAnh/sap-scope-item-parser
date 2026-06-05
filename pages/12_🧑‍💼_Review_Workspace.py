import pandas as pd
import streamlit as st

from repositories.recommendation_repository import RecommendationRepository


st.set_page_config(
    page_title="Review Workspace",
    page_icon="🧑‍💼",
    layout="wide",
)

st.title("🧑‍💼 Consultant Review Workspace")

repo = RecommendationRepository()

sessions = repo.list_sessions(limit=100)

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

    complexity_override = st.selectbox(
        "Complexity override",
        options=["", "Simple", "Medium", "Complex"],
        index=0,
    )

    effort_low_override = st.number_input(
        "Effort low override",
        min_value=0.0,
        value=float(candidate.get("effort_low_override") or 0.0),
        step=1.0,
    )

    effort_high_override = st.number_input(
        "Effort high override",
        min_value=0.0,
        value=float(candidate.get("effort_high_override") or 0.0),
        step=1.0,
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
                complexity_override=complexity_override or None,
                effort_low_override=effort_low_override
                if effort_low_override > 0
                else None,
                effort_high_override=effort_high_override
                if effort_high_override > 0
                else None,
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
