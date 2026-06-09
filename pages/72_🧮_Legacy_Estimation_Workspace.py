import streamlit as st
import pandas as pd

from repositories.in_memory_repository import init_repository, get_scope_items
from services.auth_service import login_required, require_global_role, show_user_sidebar


st.set_page_config(page_title="Estimation Workspace", page_icon="🧮", layout="wide")

init_repository()

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("CONSULTANT")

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
    dependency_count = len(item.dependencies)
    integration_count = len(item.integration_signals)

    complexity_score = (
        min(step_count, 20) * 0.6
        + min(role_count, 10) * 0.8
        + min(master_data_count, 15) * 0.5
        + min(app_count, 12) * 0.4
        + min(setup_count, 20) * 0.9
        + min(dependency_count, 10) * 0.7
        + min(integration_count, 8) * 1.2
    )

    if item.accounting_impact:
        complexity_score += 3

    if complexity_score < 10:
        complexity = "Simple"
        low, high = 8, 15
    elif complexity_score < 22:
        complexity = "Medium"
        low, high = 16, 35
    else:
        complexity = "Complex"
        low, high = 36, 65

    return {
        "Scope Item ID": item.scope_item_id,
        "Title": item.title,
        "Roles": role_count,
        "Steps": step_count,
        "Master Data": master_data_count,
        "Apps": app_count,
        "Setup Activities": setup_count,
        "Dependencies": dependency_count,
        "Integration Signals": integration_count,
        "Accounting Impact": item.accounting_impact,
        "Complexity Score": round(complexity_score, 2),
        "Complexity": complexity,
        "Effort Low": low,
        "Effort High": high,
    }


estimates = [estimate_scope_item(item) for item in scope_items]

df = pd.DataFrame(estimates)

st.subheader("Scope Item Effort Estimation")

st.dataframe(
    df,
    width="stretch",
    hide_index=True,
)

st.caption(
    "This is a first heuristic estimator. Later it should be calibrated with setup instructions, "
    "migration objects, integration dependencies, and historical actual project effort."
)
