import streamlit as st
import pandas as pd
from rapidfuzz import fuzz

from repositories.in_memory_repository import init_repository, get_scope_items


st.set_page_config(page_title="Requirement Matching", page_icon="🔎", layout="wide")

init_repository()

st.title("🔎 Requirement Matching")

scope_items = get_scope_items()

if not scope_items:
    st.warning("No Scope Items found yet. Please upload and parse a package first.")
    st.stop()

requirement = st.text_area(
    "Enter customer requirement, RFP text, or business process description",
    height=200,
    placeholder="Example: Customer needs intercompany sales where one company sells, another company ships, and the system creates customer invoice and intercompany invoice.",
)


def score_scope_item(requirement_text: str, item) -> dict:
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
        ]
    )

    score = fuzz.token_set_ratio(requirement_text.lower(), searchable_text.lower())

    return {
        "Scope Item ID": item.scope_item_id,
        "Title": item.title,
        "Country": item.country,
        "Release": item.release_version,
        "Relevance Score": round(score, 2),
        "Confidence": item.confidence,
        "Matched Text Preview": searchable_text[:300],
    }


if st.button("Match Requirements", type="primary"):
    if not requirement.strip():
        st.error("Please enter requirement text.")
        st.stop()

    results = [score_scope_item(requirement, item) for item in scope_items]

    results = sorted(results, key=lambda x: x["Relevance Score"], reverse=True)

    df = pd.DataFrame(results)

    st.subheader("Recommended Scope Items")
    st.dataframe(df, use_container_width=True)

    top = results[0]
    st.info(
        f"Top recommendation: {top['Scope Item ID']} - "
        f"{top['Title']} with score {top['Relevance Score']}"
    )
