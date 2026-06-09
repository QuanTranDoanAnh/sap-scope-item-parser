import pandas as pd
import streamlit as st

from repositories.report_template_repository import ReportTemplateRepository
from services.auth_service import login_required, require_global_role, show_user_sidebar


st.set_page_config(
    page_title="Report Template Management",
    page_icon="🎨",
    layout="wide",
)

if "current_user" not in st.session_state:
    current_user = login_required()
else:
    current_user = st.session_state["current_user"]

# show_user_sidebar()
require_global_role("ADMIN")

st.title("🎨 Report Template & Branding Management")

repo = ReportTemplateRepository()

templates = repo.list_templates()

if not templates:
    st.warning("No report templates found. Please run the MVP-15 seed SQL first.")
    st.stop()

template_options = {
    f"{t.get('template_name')} | Active={t.get('is_active')} | {t.get('id')}": t
    for t in templates
}

selected_label = st.selectbox(
    "Select report template",
    options=list(template_options.keys()),
)

selected_template = template_options[selected_label]
template_id = selected_template["id"]

sections = repo.list_template_sections(template_id)

col_left, col_right = st.columns(2)

with col_left:
    st.write("Template ID:", template_id)
    st.write("Description:", selected_template.get("description"))

with col_right:
    if selected_template.get("is_active"):
        st.success("This is the active report template.")
    else:
        if st.button("Activate This Template", type="primary"):
            repo.activate_template(template_id)
            st.success("Template activated.")
            st.rerun()

st.divider()

tab_create, tab_branding, tab_sections, tab_preview = st.tabs(
    [
        "Create Template",
        "Branding",
        "Sections",
        "Preview",
    ]
)

with tab_create:
    st.subheader("Create New Template")

    new_template_name = st.text_input("New template name")
    new_description = st.text_area("Description")
    new_company_name = st.text_input("Company name", value="Your Company")
    new_report_title = st.text_input(
        "Report title",
        value="SAP Scope and Fit-Gap Assessment Report",
    )
    new_report_subtitle = st.text_input(
        "Report subtitle",
        value="Generated from SAP Scope Item Parser / Presales Scoping Assistant",
    )
    new_primary_color_hex = st.text_input("Primary color HEX", value="#1F4E79")
    new_footer_text = st.text_input(
        "Footer text",
        value="Confidential - For assessment and proposal preparation only",
    )
    new_disclaimer_text = st.text_area(
        "Disclaimer",
        value=(
            "This report is generated based on extracted customer requirements, "
            "SAP Best Practice Scope Item matching results, consultant review inputs, "
            "and configurable estimation rules. All recommendations should be validated "
            "before final proposal submission."
        ),
    )
    new_created_by = st.text_input("Created by")

    if st.button("Create Template"):
        if not new_template_name.strip():
            st.error("Template name is required.")
        else:
            try:
                new_id = repo.create_template(
                    template_name=new_template_name,
                    description=new_description,
                    company_name=new_company_name,
                    report_title=new_report_title,
                    report_subtitle=new_report_subtitle,
                    primary_color_hex=new_primary_color_hex,
                    footer_text=new_footer_text,
                    disclaimer_text=new_disclaimer_text,
                    created_by=new_created_by or None,
                    is_active=False,
                )

                default_sections = [
                    ("EXECUTIVE_SUMMARY", "Executive Summary", 1),
                    ("COVERAGE_ANALYSIS", "Requirement Coverage Analysis", 2),
                    ("FIT_GAP", "Fit-to-Standard / Fit-Gap Assessment", 3),
                    ("RECOMMENDED_SCOPE", "Recommended Scope Items", 4),
                    ("EFFORT_ESTIMATION", "Effort Estimation", 5),
                    (
                        "ASSUMPTIONS_EXCLUSIONS",
                        "Assumptions, Exclusions, and Consultant Notes",
                        6,
                    ),
                    ("APPENDIX", "Appendix", 7),
                ]

                for key, title, order in default_sections:
                    repo.upsert_section(
                        template_id=new_id,
                        section_key=key,
                        section_title=title,
                        section_order=order,
                        is_enabled=True,
                        intro_text="",
                    )

                st.success(f"Created template: {new_id}")
                st.rerun()

            except Exception as exc:
                st.error("Failed to create template.")
                st.exception(exc)

with tab_branding:
    st.subheader("Branding Configuration")

    template_name = st.text_input(
        "Template name",
        value=selected_template.get("template_name") or "",
        key="edit_template_name",
    )

    description = st.text_area(
        "Description",
        value=selected_template.get("description") or "",
        key="edit_description",
    )

    company_name = st.text_input(
        "Company name",
        value=selected_template.get("company_name") or "",
        key="edit_company_name",
    )

    report_title = st.text_input(
        "Report title",
        value=selected_template.get("report_title") or "",
        key="edit_report_title",
    )

    report_subtitle = st.text_input(
        "Report subtitle",
        value=selected_template.get("report_subtitle") or "",
        key="edit_report_subtitle",
    )

    primary_color_hex = st.text_input(
        "Primary color HEX",
        value=selected_template.get("primary_color_hex") or "#1F4E79",
        key="edit_primary_color_hex",
    )

    footer_text = st.text_input(
        "Footer text",
        value=selected_template.get("footer_text") or "",
        key="edit_footer_text",
    )

    disclaimer_text = st.text_area(
        "Disclaimer text",
        value=selected_template.get("disclaimer_text") or "",
        height=140,
        key="edit_disclaimer_text",
    )

    if st.button("Save Branding", type="primary"):
        try:
            repo.update_template(
                template_id=template_id,
                template_name=template_name,
                description=description,
                company_name=company_name,
                report_title=report_title,
                report_subtitle=report_subtitle,
                primary_color_hex=primary_color_hex,
                footer_text=footer_text,
                disclaimer_text=disclaimer_text,
            )
            st.success("Template branding saved.")
            st.rerun()

        except Exception as exc:
            st.error("Failed to save template branding.")
            st.exception(exc)

with tab_sections:
    st.subheader("Report Sections")

    if sections:
        st.dataframe(
            pd.DataFrame(sections)[
                [
                    "section_key",
                    "section_title",
                    "section_order",
                    "is_enabled",
                    "intro_text",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No sections configured.")

    st.markdown("### Edit Section")

    section_options = {
        f"{s.get('section_order')} | {s.get('section_key')} | {s.get('section_title')}": s
        for s in sections
    }

    if section_options:
        selected_section_label = st.selectbox(
            "Select section",
            options=list(section_options.keys()),
        )

        selected_section = section_options[selected_section_label]

        section_key = selected_section["section_key"]

        section_title = st.text_input(
            "Section title",
            value=selected_section.get("section_title") or "",
            key=f"title_{section_key}",
        )

        section_order = st.number_input(
            "Section order",
            min_value=1,
            value=int(selected_section.get("section_order") or 1),
            step=1,
            key=f"order_{section_key}",
        )

        is_enabled = st.checkbox(
            "Enabled",
            value=bool(selected_section.get("is_enabled")),
            key=f"enabled_{section_key}",
        )

        intro_text = st.text_area(
            "Intro text",
            value=selected_section.get("intro_text") or "",
            height=120,
            key=f"intro_{section_key}",
        )

        if st.button("Save Section", type="primary"):
            try:
                repo.upsert_section(
                    template_id=template_id,
                    section_key=section_key,
                    section_title=section_title,
                    section_order=section_order,
                    is_enabled=is_enabled,
                    intro_text=intro_text,
                )
                st.success("Section saved.")
                st.rerun()

            except Exception as exc:
                st.error("Failed to save section.")
                st.exception(exc)

with tab_preview:
    st.subheader("Template Preview")

    st.markdown(f"## {selected_template.get('report_title')}")
    st.markdown(f"**{selected_template.get('report_subtitle') or ''}**")
    st.write("Company:", selected_template.get("company_name"))
    st.write("Primary color:", selected_template.get("primary_color_hex"))
    st.write("Footer:", selected_template.get("footer_text"))

    st.markdown("### Enabled Sections")

    enabled_sections = [s for s in sections if s.get("is_enabled")]

    for section in sorted(enabled_sections, key=lambda x: x.get("section_order") or 0):
        st.markdown(
            f"**{section.get('section_order')}. {section.get('section_title')}**"
        )
        if section.get("intro_text"):
            st.caption(section.get("intro_text"))

    st.markdown("### Disclaimer")
    st.write(selected_template.get("disclaimer_text"))
