import streamlit as st
import pandas as pd

from repositories.in_memory_repository import init_repository, get_scope_items


st.set_page_config(page_title="Estimation Workspace", page_icon="🧮", layout="wide")

init_repository()

st.title("🧮 Estimation Workspace")

scope_items = get_scope_items()

if not scope_items:
    st.warning("No Scope Items found yet. Please upload and parse a package first.")
    st.stop()


def estimate_scope_item(item) -> dict:
    role_count = len(item.roles)
    step_count = len(item.process_steps)
    master_data_count = len(item.master_data)
    app_count = len(item.apps)
    setup_count = len(item.setup_activities)

    complexity_score = (
        min(step_count, 10) * 0.8
        + min(role_count, 8) * 0.7
        + min(master_data_count, 8) * 0.6
        + min(app_count, 8) * 0.4
        + min(setup_count, 10) * 1.0
    )

    if complexity_score < 8:
        complexity = "Simple"
        low, high = 8, 15
    elif complexity_score < 16:
        complexity = "Medium"
        low, high = 16, 30
    else:
        complexity = "Complex"
        low, high = 31, 55

    return {
        "Scope Item ID": item.scope_item_id,
        "Title": item.title,
        "Roles": role_count,
        "Steps": step_count,
        "Master Data": master_data_count,
        "Apps": app_count,
        "Setup Activities": setup_count,
        "Complexity Score": round(complexity_score, 2),
        "Complexity": complexity,
        "Effort Low": low,
        "Effort High": high,
    }


estimates = [estimate_scope_item(item) for item in scope_items]
df = pd.DataFrame(estimates)

st.dataframe(df, use_container_width=True)

st.caption(
    "This is a first heuristic estimator. Later it should be calibrated with setup instructions, migration objects, integration dependencies, and historical actuals."
)
