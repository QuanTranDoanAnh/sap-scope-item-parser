import pandas as pd
import streamlit as st

from repositories.rule_repository import RuleRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar


st.set_page_config(
    page_title="Rule Management",
    page_icon="⚙️",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

st.title("⚙️ Rule Management and Calibration")

repo = RuleRepository()

rule_sets = repo.list_rule_sets()

st.subheader("Rule Sets")

if not rule_sets:
    st.warning("No rule sets found. Please run the MVP-13 seed SQL first.")
    st.stop()

rule_set_options = {
    f"{r.get('rule_set_name')} | Active={r.get('is_active')} | {r.get('id')}": r
    for r in rule_sets
}

selected_label = st.selectbox(
    "Select rule set",
    options=list(rule_set_options.keys()),
)

selected_rule_set = rule_set_options[selected_label]
rule_set_id = selected_rule_set["id"]

col_a, col_b = st.columns(2)

with col_a:
    st.write("Selected Rule Set ID:", rule_set_id)
    st.write("Description:", selected_rule_set.get("description"))

with col_b:
    if not selected_rule_set.get("is_active"):
        if st.button("Activate This Rule Set", type="primary"):
            repo.activate_rule_set(rule_set_id)
            st.success("Rule set activated.")
            st.rerun()
    else:
        st.success("This is the active rule set.")

st.divider()

tab_create, tab_coverage, tab_keywords, tab_effort = st.tabs(
    [
        "Create Rule Set",
        "Coverage Thresholds",
        "Fit-Gap Keywords",
        "Effort Profiles",
    ]
)

with tab_create:
    st.subheader("Create New Rule Set")

    new_name = st.text_input("Rule set name")
    new_description = st.text_area("Description")
    new_created_by = st.text_input("Created by")

    if st.button("Create Rule Set"):
        if not new_name.strip():
            st.error("Rule set name is required.")
        else:
            try:
                new_id = repo.create_rule_set(
                    rule_set_name=new_name,
                    description=new_description,
                    created_by=new_created_by or None,
                    is_active=False,
                )
                st.success(f"Created rule set: {new_id}")
                st.rerun()
            except Exception as exc:
                st.error("Failed to create rule set.")
                st.exception(exc)

with tab_coverage:
    st.subheader("Coverage Threshold Rules")

    thresholds = repo.get_coverage_thresholds(rule_set_id)

    c1, c2, c3 = st.columns(3)

    with c1:
        covered_threshold = st.number_input(
            "Covered threshold",
            min_value=0.0,
            max_value=1.0,
            value=float(thresholds.get("covered_threshold", 0.60)),
            step=0.01,
        )

    with c2:
        partially_covered_threshold = st.number_input(
            "Partially covered threshold",
            min_value=0.0,
            max_value=1.0,
            value=float(thresholds.get("partially_covered_threshold", 0.45)),
            step=0.01,
        )

    with c3:
        weak_threshold = st.number_input(
            "Weak threshold",
            min_value=0.0,
            max_value=1.0,
            value=float(thresholds.get("weak_threshold", 0.25)),
            step=0.01,
        )

    c4, c5, c6 = st.columns(3)

    with c4:
        use_rank_gap = st.checkbox(
            "Use rank gap",
            value=bool(thresholds.get("use_rank_gap", True)),
        )

    with c5:
        rank_gap_threshold = st.number_input(
            "Rank gap threshold",
            min_value=0.0,
            max_value=1.0,
            value=float(thresholds.get("rank_gap_threshold", 0.08)),
            step=0.01,
        )

    with c6:
        evidence_bonus_enabled = st.checkbox(
            "Evidence bonus enabled",
            value=bool(thresholds.get("evidence_bonus_enabled", True)),
        )

    if st.button("Save Coverage Thresholds", type="primary"):
        try:
            repo.upsert_coverage_thresholds(
                rule_set_id=rule_set_id,
                covered_threshold=covered_threshold,
                partially_covered_threshold=partially_covered_threshold,
                weak_threshold=weak_threshold,
                use_rank_gap=use_rank_gap,
                rank_gap_threshold=rank_gap_threshold,
                evidence_bonus_enabled=evidence_bonus_enabled,
            )
            st.success("Coverage thresholds saved.")
        except Exception as exc:
            st.error("Failed to save coverage thresholds.")
            st.exception(exc)

with tab_keywords:
    st.subheader("Fit-Gap Keyword Rules")

    keywords = repo.list_fit_gap_keywords(rule_set_id)

    if keywords:
        keyword_df = pd.DataFrame(keywords)
        st.dataframe(
            keyword_df[["id", "category", "keyword", "weight", "is_active"]],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No keywords configured for this rule set.")

    st.markdown("### Add Keyword")

    k1, k2, k3, k4 = st.columns(4)

    with k1:
        category = st.selectbox(
            "Category",
            options=["INTEGRATION", "EXTENSION", "CONFIGURATION", "HIGH_RISK"],
        )

    with k2:
        keyword = st.text_input("Keyword")

    with k3:
        weight = st.number_input(
            "Weight",
            min_value=0.0,
            value=1.0,
            step=0.1,
        )

    with k4:
        is_active = st.checkbox("Active", value=True)

    if st.button("Add Keyword"):
        if not keyword.strip():
            st.error("Keyword is required.")
        else:
            try:
                repo.add_fit_gap_keyword(
                    rule_set_id=rule_set_id,
                    category=category,
                    keyword=keyword,
                    weight=weight,
                    is_active=is_active,
                )
                st.success("Keyword added.")
                st.rerun()
            except Exception as exc:
                st.error("Failed to add keyword.")
                st.exception(exc)

    st.markdown("### Delete Keyword")

    keyword_options = {
        f"{k.get('category')} | {k.get('keyword')} | {k.get('id')}": k.get("id")
        for k in keywords
    }

    if keyword_options:
        selected_keyword = st.selectbox(
            "Select keyword to delete",
            options=list(keyword_options.keys()),
        )

        if st.button("Delete Selected Keyword"):
            try:
                repo.delete_fit_gap_keyword(keyword_options[selected_keyword])
                st.success("Keyword deleted.")
                st.rerun()
            except Exception as exc:
                st.error("Failed to delete keyword.")
                st.exception(exc)

with tab_effort:
    st.subheader("Effort Profiles")

    effort_profiles = repo.list_effort_profiles(rule_set_id)

    if effort_profiles:
        st.dataframe(
            pd.DataFrame(effort_profiles)[
                [
                    "complexity_class",
                    "effort_explore",
                    "effort_realize",
                    "effort_test",
                    "effort_deploy",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("### Edit Effort Profile")

    complexity_class = st.selectbox(
        "Complexity Class",
        options=["Simple", "Medium", "Complex"],
    )

    existing = next(
        (
            row
            for row in effort_profiles
            if row.get("complexity_class") == complexity_class
        ),
        {},
    )

    e1, e2, e3, e4 = st.columns(4)

    with e1:
        effort_explore = st.number_input(
            "Explore",
            min_value=0.0,
            value=float(existing.get("effort_explore") or 0),
            step=0.5,
        )

    with e2:
        effort_realize = st.number_input(
            "Realize",
            min_value=0.0,
            value=float(existing.get("effort_realize") or 0),
            step=0.5,
        )

    with e3:
        effort_test = st.number_input(
            "Test",
            min_value=0.0,
            value=float(existing.get("effort_test") or 0),
            step=0.5,
        )

    with e4:
        effort_deploy = st.number_input(
            "Deploy",
            min_value=0.0,
            value=float(existing.get("effort_deploy") or 0),
            step=0.5,
        )

    if st.button("Save Effort Profile", type="primary"):
        try:
            repo.upsert_effort_profile(
                rule_set_id=rule_set_id,
                complexity_class=complexity_class,
                effort_explore=effort_explore,
                effort_realize=effort_realize,
                effort_test=effort_test,
                effort_deploy=effort_deploy,
            )
            st.success("Effort profile saved.")
            st.rerun()
        except Exception as exc:
            st.error("Failed to save effort profile.")
            st.exception(exc)
