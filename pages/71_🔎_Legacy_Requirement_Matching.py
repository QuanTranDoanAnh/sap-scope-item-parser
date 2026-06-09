import streamlit as st
import pandas as pd
from rapidfuzz import fuzz

from repositories.in_memory_repository import init_repository, get_scope_items
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.semantic_matching_service import SemanticMatchingService


st.set_page_config(page_title="Requirement Matching", page_icon="🔎", layout="wide")

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

init_repository()

st.title("🔎 Requirement Matching")

scope_items = get_scope_items()

if not scope_items:
    st.warning("No Scope Items found yet. Please upload and parse a package first.")
    st.stop()

requirement = st.text_area(
    "Enter customer requirement, RFP text, or business process description",
    height=200,
    placeholder=(
        "Example: Customer needs intercompany sales where one company sells, "
        "another company ships, and the system creates customer invoice, "
        "intercompany invoice, and AP accounting document."
    ),
)

match_mode = st.radio(
    "Matching mode",
    options=["Semantic Search", "Keyword Search", "Hybrid"],
    horizontal=True,
)

match_count = st.slider(
    "Number of semantic chunks to retrieve",
    min_value=5,
    max_value=50,
    value=20,
    step=5,
)


def keyword_score_scope_item(requirement_text: str, item) -> dict:
    searchable_text = " ".join(
        [
            item.scope_item_id or "",
            item.title or "",
            item.purpose or "",
            " ".join(item.roles),
            " ".join(item.master_data),
            " ".join(item.process_steps),
            " ".join(item.apps),
            " ".join(item.setup_activities),
            " ".join(item.dependencies),
            " ".join(item.integration_signals),
        ]
    )

    score = fuzz.token_set_ratio(requirement_text.lower(), searchable_text.lower())

    return {
        "Scope Item ID": item.scope_item_id,
        "Title": item.title,
        "Country": item.country,
        "Release": item.release_version,
        "Keyword Score": round(score, 2),
        "Matched Text Preview": searchable_text[:500],
    }


if st.button("Match Requirements", type="primary"):
    if not requirement.strip():
        st.error("Please enter requirement text.")
        st.stop()

    if match_mode == "Keyword Search":
        results = [keyword_score_scope_item(requirement, item) for item in scope_items]

        results = sorted(results, key=lambda x: x["Keyword Score"], reverse=True)

        st.subheader("Keyword Search Results")
        st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)

    elif match_mode == "Semantic Search":
        try:
            service = SemanticMatchingService()

            with st.spinner("Running semantic search..."):
                chunk_rows = service.search(requirement, match_count=match_count)
                aggregated = service.aggregate_by_scope_item(chunk_rows)

            st.subheader("Semantic Search Results")
            st.dataframe(
                pd.DataFrame(aggregated), use_container_width=True, hide_index=True
            )

            st.subheader("Matched Evidence Chunks")
            for row in chunk_rows:
                with st.expander(
                    f"{row['scope_item_code']} | {row['chunk_type']} | similarity={row['similarity']:.4f}"
                ):
                    st.write("Title:", row.get("title"))
                    st.write("Source:", row.get("source_file_name"))
                    st.write(row.get("chunk_text"))

        except Exception as exc:
            st.error(
                "Semantic search failed. Please ensure the vector index has been built."
            )
            st.exception(exc)

    else:
        try:
            keyword_results = [
                keyword_score_scope_item(requirement, item) for item in scope_items
            ]

            keyword_map = {row["Scope Item ID"]: row for row in keyword_results}

            service = SemanticMatchingService()

            with st.spinner("Running hybrid search..."):
                chunk_rows = service.search(requirement, match_count=match_count)
                semantic_results = service.aggregate_by_scope_item(chunk_rows)

            hybrid_rows = []

            for sem in semantic_results:
                scope_id = sem["Scope Item ID"]
                kw = keyword_map.get(scope_id, {})
                keyword_score = kw.get("Keyword Score", 0)

                # Convert similarity 0-1 into 0-100
                semantic_score = sem["Best Similarity"] * 100

                hybrid_score = semantic_score * 0.75 + keyword_score * 0.25

                hybrid_rows.append(
                    {
                        "Scope Item ID": scope_id,
                        "Title": sem["Title"],
                        "Country": sem["Country"],
                        "Release": sem["Release"],
                        "Hybrid Score": round(hybrid_score, 2),
                        "Semantic Score": round(semantic_score, 2),
                        "Keyword Score": round(keyword_score, 2),
                        "Best Chunk Type": sem["Best Chunk Type"],
                        "Best Evidence": sem["Best Evidence"],
                        "Source File": sem["Source File"],
                    }
                )

            hybrid_rows = sorted(
                hybrid_rows,
                key=lambda x: x["Hybrid Score"],
                reverse=True,
            )

            st.subheader("Hybrid Search Results")
            st.dataframe(
                pd.DataFrame(hybrid_rows), use_container_width=True, hide_index=True
            )

            st.subheader("Matched Evidence Chunks")
            for row in chunk_rows:
                with st.expander(
                    f"{row['scope_item_code']} | {row['chunk_type']} | similarity={row['similarity']:.4f}"
                ):
                    st.write("Title:", row.get("title"))
                    st.write("Source:", row.get("source_file_name"))
                    st.write(row.get("chunk_text"))

        except Exception as exc:
            st.error(
                "Hybrid search failed. Please ensure the vector index has been built."
            )
            st.exception(exc)
