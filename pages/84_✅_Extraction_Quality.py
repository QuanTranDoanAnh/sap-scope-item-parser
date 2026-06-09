import streamlit as st
import pandas as pd

from repositories.in_memory_repository import init_repository, get_scope_items
from services.auth_service import login_required, require_global_role, show_user_sidebar
from services.quality_service import (
    build_quality_summary,
    build_quality_issue_rows,
)


st.set_page_config(
    page_title="Extraction Quality",
    page_icon="✅",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

init_repository()

st.title("✅ Extraction Quality Dashboard")

scope_items = get_scope_items()

if not scope_items:
    st.warning("No Scope Items found yet. Please upload and parse a package first.")
    st.stop()

summary_rows = build_quality_summary(scope_items)
issue_rows = build_quality_issue_rows(scope_items)

summary_df = pd.DataFrame(summary_rows)
issues_df = pd.DataFrame(issue_rows)

total_scope_items = len(scope_items)
good_count = len(summary_df[summary_df["Quality Class"] == "GOOD"])
review_count = len(summary_df[summary_df["Quality Class"] == "REVIEW_NEEDED"])
poor_count = len(summary_df[summary_df["Quality Class"] == "POOR"])

col1, col2, col3, col4 = st.columns(4)

col1.metric("Scope Items", total_scope_items)
col2.metric("Good", good_count)
col3.metric("Review Needed", review_count)
col4.metric("Poor", poor_count)

st.divider()

st.subheader("Quality Summary")

quality_filter = st.multiselect(
    "Filter by quality class",
    options=["GOOD", "REVIEW_NEEDED", "POOR"],
    default=["GOOD", "REVIEW_NEEDED", "POOR"],
)

filtered_summary_df = summary_df[summary_df["Quality Class"].isin(quality_filter)]

st.dataframe(filtered_summary_df, width="stretch")

st.divider()

st.subheader("Extraction Issues")

if issues_df.empty:
    st.success("No extraction quality issues found.")
else:
    severity_filter = st.multiselect(
        "Filter by severity",
        options=["HIGH", "MEDIUM", "LOW"],
        default=["HIGH", "MEDIUM", "LOW"],
    )

    filtered_issues_df = issues_df[issues_df["Severity"].isin(severity_filter)]

    st.dataframe(filtered_issues_df, width="stretch")

    st.download_button(
        label="Download Quality Issues CSV",
        data=filtered_issues_df.to_csv(index=False).encode("utf-8"),
        file_name="scope_item_extraction_quality_issues.csv",
        mime="text/csv",
    )
