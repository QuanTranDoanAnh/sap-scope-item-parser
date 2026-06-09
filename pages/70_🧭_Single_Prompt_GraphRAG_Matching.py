import pandas as pd
import streamlit as st

from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.graphrag_service import GraphRAGService
from config.sap_business_intents import (
    detect_business_intents,
    collect_lexical_terms,
    collect_title_terms,
    debug_intent_scores,
)
from repositories.recommendation_repository import RecommendationRepository


st.set_page_config(
    page_title="GraphRAG Matching",
    page_icon="🧭",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

st.title("🧭 GraphRAG Requirement Matching")

# ---------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------

if "graphrag_result" not in st.session_state:
    st.session_state["graphrag_result"] = None

if "graphrag_requirement_text" not in st.session_state:
    st.session_state["graphrag_requirement_text"] = ""

if "graphrag_candidates" not in st.session_state:
    st.session_state["graphrag_candidates"] = []

if "graphrag_chunk_matches" not in st.session_state:
    st.session_state["graphrag_chunk_matches"] = []

if "graphrag_semantic_match_count" not in st.session_state:
    st.session_state["graphrag_semantic_match_count"] = 30

if "graphrag_top_scope_items" not in st.session_state:
    st.session_state["graphrag_top_scope_items"] = 10


st.markdown(
    """
    This page combines:
    - Supabase pgvector semantic search
    - Neo4j graph expansion
    - Optional LLM explanation
    """
)

# ---------------------------------------------------------------------
# Input section
# ---------------------------------------------------------------------

requirement_text = st.text_area(
    "Customer requirement / RFP text / workshop note",
    height=220,
    placeholder=(
        "Example: We need intercompany sales where one company sells to the customer, "
        "another company ships the goods, and the system creates customer invoice, "
        "intercompany invoice, and AP accounting document automatically."
    ),
    key="requirement_text_input",
)

with st.expander("Debug: detected SAP business intents"):
    if requirement_text.strip():
        detected = detect_business_intents(requirement_text)
        st.write("Detected intents:", [rule.intent for rule in detected])
        st.write("Lexical terms:", collect_lexical_terms(requirement_text))
        st.write("Title terms:", collect_title_terms(requirement_text))
        st.dataframe(
            pd.DataFrame(debug_intent_scores(requirement_text)),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Enter requirement text to see detected intents.")

col1, col2, col3 = st.columns(3)

with col1:
    semantic_match_count = st.slider(
        "Semantic chunks to retrieve",
        min_value=10,
        max_value=100,
        value=30,
        step=10,
    )

with col2:
    top_scope_items = st.slider(
        "Top scope items to analyze with graph",
        min_value=3,
        max_value=20,
        value=10,
        step=1,
    )

with col3:
    generate_explanations = st.checkbox(
        "Generate LLM explanations",
        value=False,
        help="Turn on after the ranking looks correct. This calls OpenAI chat completion.",
    )

# ---------------------------------------------------------------------
# Run GraphRAG section
# ---------------------------------------------------------------------

if st.button("Run GraphRAG Matching", type="primary"):
    if not requirement_text.strip():
        st.error("Please enter requirement text.")
        st.stop()

    service = None

    try:
        service = GraphRAGService()

        with st.spinner("Running semantic search + graph expansion..."):
            result = service.match_requirements(
                requirement_text=requirement_text,
                semantic_match_count=semantic_match_count,
                top_scope_items=top_scope_items,
                generate_explanations=generate_explanations,
            )

        candidates = result.get("candidates", [])
        chunk_matches = result.get("chunk_matches", [])

        if not candidates:
            st.warning("No matching Scope Items found.")
            st.stop()

        # Store result in session_state.
        st.session_state["graphrag_result"] = result
        st.session_state["graphrag_requirement_text"] = requirement_text
        st.session_state["graphrag_candidates"] = candidates
        st.session_state["graphrag_chunk_matches"] = chunk_matches
        st.session_state["graphrag_semantic_match_count"] = semantic_match_count
        st.session_state["graphrag_top_scope_items"] = top_scope_items

        st.success(
            "GraphRAG matching completed. You can now save the result as a review session."
        )

    except Exception as exc:
        st.error("GraphRAG matching failed.")
        st.exception(exc)

    finally:
        if service:
            service.close()


# ---------------------------------------------------------------------
# Display results from session_state
# ---------------------------------------------------------------------

result = st.session_state.get("graphrag_result")
candidates = st.session_state.get("graphrag_candidates", [])
chunk_matches = st.session_state.get("graphrag_chunk_matches", [])
saved_requirement_text = st.session_state.get("graphrag_requirement_text", "")
saved_semantic_match_count = st.session_state.get("graphrag_semantic_match_count", 30)
saved_top_scope_items = st.session_state.get("graphrag_top_scope_items", 10)

if result and candidates:
    st.divider()
    st.subheader("GraphRAG Recommendations")

    table_rows = []

    for item in candidates:
        table_rows.append(
            {
                "Scope Item ID": item.get("Scope Item ID"),
                "Title": item.get("Title"),
                "Country": item.get("Country"),
                "Release": item.get("Release"),
                "Final Score": item.get("Final Score"),
                "Semantic Score": item.get("Semantic Score", 0),
                "Lexical Score": item.get("Lexical Score", 0),
                "Graph Score": item.get("Graph Score", 0),
                "Rule Boost": item.get("Rule Boost", 0),
                "Matched Intents": ", ".join(item.get("Matched Intents") or []),
                "Recall Source": item.get("Recall Source", ""),
                "Best Chunk Type": item.get("Best Chunk Type", ""),
                "Source File": item.get("Source File", ""),
            }
        )

    st.dataframe(
        pd.DataFrame(table_rows),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("Debug: Candidate Scope Item IDs")
    st.write([item.get("Scope Item ID") for item in candidates])

    # -----------------------------------------------------------------
    # Save Recommendation Session
    # -----------------------------------------------------------------

    st.divider()
    st.subheader("Save Recommendation Session")

    session_name = st.text_input(
        "Session name",
        value="New SAP Scope Recommendation Session",
        key="save_session_name",
    )

    created_by = st.text_input(
        "Created by",
        value="",
        key="save_created_by",
    )

    if st.button("Save GraphRAG Result as Review Session", type="primary"):
        try:
            repo = RecommendationRepository()

            with st.spinner("Saving recommendation session to Supabase..."):
                session_id = repo.create_session_with_candidates(
                    session_name=session_name,
                    requirement_text=saved_requirement_text,
                    semantic_match_count=saved_semantic_match_count,
                    top_scope_items=saved_top_scope_items,
                    candidates=candidates,
                    created_by=created_by or None,
                )

            st.success(f"Recommendation session saved. Session ID: {session_id}")

        except Exception as exc:
            st.error("Failed to save recommendation session.")
            st.exception(exc)

    # -----------------------------------------------------------------
    # Candidate Details
    # -----------------------------------------------------------------

    st.divider()
    st.subheader("Candidate Details")

    for rank, item in enumerate(candidates, start=1):
        with st.expander(
            f"#{rank} | {item.get('Scope Item ID')} | {item.get('Title')} | Final Score: {item.get('Final Score')}"
        ):
            graph = item.get("Graph Context") or {}
            related = item.get("Related Scope Items") or []

            col_a, col_b, col_c = st.columns(3)

            col_a.metric("Semantic Score", item.get("Semantic Score", 0))
            col_b.metric("Graph Score", item.get("Graph Score", 0))
            col_c.metric("Final Score", item.get("Final Score", 0))

            st.markdown("### Best Evidence")
            st.write(item.get("Best Evidence"))

            st.markdown("### Graph Context")

            tab_roles, tab_steps, tab_apps, tab_md, tab_related, tab_explanation = (
                st.tabs(
                    [
                        "Roles",
                        "Process Steps",
                        "Apps",
                        "Master Data",
                        "Related Scope Items",
                        "Explanation",
                    ]
                )
            )

            with tab_roles:
                st.write(graph.get("roles") or "No roles found.")

            with tab_steps:
                process_steps = graph.get("process_steps") or []
                if process_steps:
                    st.dataframe(
                        pd.DataFrame(process_steps),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.write("No process steps found.")

            with tab_apps:
                st.write(graph.get("apps") or "No apps found.")

            with tab_md:
                st.write(graph.get("master_data") or "No master data found.")

                st.markdown("### Integration Signals")
                st.write(
                    graph.get("integration_signals") or "No integration signals found."
                )

                st.markdown("### Accounting Impact")
                st.write("Yes" if graph.get("accounting_impact") else "No")

            with tab_related:
                if related:
                    st.dataframe(
                        pd.DataFrame(related),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.write("No related scope items found.")

            with tab_explanation:
                if item.get("Explanation"):
                    st.markdown(item["Explanation"])
                else:
                    st.info(
                        "LLM explanation was not generated. Enable the checkbox and rerun."
                    )

    # -----------------------------------------------------------------
    # Raw Matched Evidence Chunks
    # -----------------------------------------------------------------

    st.divider()
    st.subheader("Raw Matched Evidence Chunks")

    for row in chunk_matches:
        with st.expander(
            f"{row.get('scope_item_code')} | {row.get('chunk_type')} | similarity={row.get('similarity', 0):.4f}"
        ):
            st.write("Title:", row.get("title"))
            st.write("Source:", row.get("source_file_name"))
            st.write(row.get("chunk_text"))

else:
    st.info("Run GraphRAG Matching to generate recommendations.")
