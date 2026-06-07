from io import BytesIO
from typing import Any

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor


def build_dda_report_docx_bytes(
    extraction_session: dict[str, Any],
    recommendation_session: dict[str, Any],
    coverage_summary: dict[str, Any],
    fit_gap_summary: dict[str, Any],
    coverage_rows: list[dict[str, Any]],
    fit_gap_rows: list[dict[str, Any]],
    recommendation_candidates: list[dict[str, Any]],
    estimates: list[dict[str, Any]],
    workstream_summary: list[dict[str, Any]],
    phase_summary: dict[str, float],
    report_template: dict[str, Any] | None = None,
) -> bytes:
    report_template = report_template or {}
    template = report_template.get("template") or {}
    sections = report_template.get("sections") or []

    enabled_sections = {
        section.get("section_key"): section
        for section in sections
        if section.get("is_enabled", True)
    }

    doc = Document()

    setup_document_styles(doc)

    add_title_page(
        doc=doc,
        extraction_session=extraction_session,
        recommendation_session=recommendation_session,
        template=template,
    )

    if "EXECUTIVE_SUMMARY" in enabled_sections:
        add_template_intro(doc, enabled_sections["EXECUTIVE_SUMMARY"])
        add_executive_summary(
            doc=doc,
            coverage_summary=coverage_summary,
            fit_gap_summary=fit_gap_summary,
            phase_summary=phase_summary,
            section_title=enabled_sections["EXECUTIVE_SUMMARY"].get("section_title"),
        )

    if "COVERAGE_ANALYSIS" in enabled_sections:
        add_template_intro(doc, enabled_sections["COVERAGE_ANALYSIS"])
        add_requirement_coverage_section(
            doc=doc,
            coverage_summary=coverage_summary,
            coverage_rows=coverage_rows,
            section_title=enabled_sections["COVERAGE_ANALYSIS"].get("section_title"),
        )

    if "FIT_GAP" in enabled_sections:
        add_template_intro(doc, enabled_sections["FIT_GAP"])
        add_fit_gap_section(
            doc=doc,
            fit_gap_summary=fit_gap_summary,
            fit_gap_rows=fit_gap_rows,
            section_title=enabled_sections["FIT_GAP"].get("section_title"),
        )

    if "RECOMMENDED_SCOPE" in enabled_sections:
        add_template_intro(doc, enabled_sections["RECOMMENDED_SCOPE"])
        add_scope_item_section(
            doc=doc,
            recommendation_candidates=recommendation_candidates,
            section_title=enabled_sections["RECOMMENDED_SCOPE"].get("section_title"),
        )

    if "EFFORT_ESTIMATION" in enabled_sections:
        add_template_intro(doc, enabled_sections["EFFORT_ESTIMATION"])
        add_estimation_section(
            doc=doc,
            estimates=estimates,
            workstream_summary=workstream_summary,
            phase_summary=phase_summary,
            section_title=enabled_sections["EFFORT_ESTIMATION"].get("section_title"),
        )

    if "ASSUMPTIONS_EXCLUSIONS" in enabled_sections:
        add_template_intro(doc, enabled_sections["ASSUMPTIONS_EXCLUSIONS"])
        add_assumptions_and_exclusions_section(
            doc=doc,
            recommendation_candidates=recommendation_candidates,
            section_title=enabled_sections["ASSUMPTIONS_EXCLUSIONS"].get(
                "section_title"
            ),
        )

    if "APPENDIX" in enabled_sections:
        add_template_intro(doc, enabled_sections["APPENDIX"])
        add_appendix_section(
            doc=doc,
            coverage_rows=coverage_rows,
            fit_gap_rows=fit_gap_rows,
            section_title=enabled_sections["APPENDIX"].get("section_title"),
            template=template,
        )

    output = BytesIO()
    doc.save(output)
    return output.getvalue()


def setup_document_styles(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)

    styles = doc.styles

    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(9)

    styles["Heading 1"].font.name = "Arial"
    styles["Heading 1"].font.size = Pt(16)
    styles["Heading 1"].font.bold = True
    styles["Heading 1"].font.color.rgb = RGBColor(31, 78, 121)

    styles["Heading 2"].font.name = "Arial"
    styles["Heading 2"].font.size = Pt(13)
    styles["Heading 2"].font.bold = True
    styles["Heading 2"].font.color.rgb = RGBColor(31, 78, 121)

    styles["Heading 3"].font.name = "Arial"
    styles["Heading 3"].font.size = Pt(11)
    styles["Heading 3"].font.bold = True


def add_title_page(
    doc: Document,
    extraction_session: dict[str, Any],
    recommendation_session: dict[str, Any],
    template: dict[str, Any] | None = None,
) -> None:

    template = template or {}

    report_title = (
        template.get("report_title") or "SAP Scope and Fit-Gap Assessment Report"
    )
    report_subtitle = (
        template.get("report_subtitle")
        or "Generated from SAP Scope Item Parser / Presales Scoping Assistant"
    )
    company_name = template.get("company_name") or ""

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run(report_title)
    run.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = RGBColor(31, 78, 121)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run(report_subtitle).italic = True

    doc.add_paragraph("")

    table = doc.add_table(rows=0, cols=2)
    table.style = "Table Grid"

    add_key_value_row(
        table, "Requirement Session", extraction_session.get("session_name")
    )
    add_key_value_row(
        table, "Recommendation Session", recommendation_session.get("session_name")
    )
    add_key_value_row(table, "Created By", recommendation_session.get("created_by"))
    add_key_value_row(
        table, "Recommendation Status", recommendation_session.get("status")
    )
    add_key_value_row(table, "Created At", recommendation_session.get("created_at"))
    add_key_value_row(table, "Company", company_name)

    doc.add_page_break()


def add_executive_summary(
    doc: Document,
    coverage_summary: dict[str, Any],
    fit_gap_summary: dict[str, Any],
    phase_summary: dict[str, float],
    section_title: str | None = None,
) -> None:
    doc.add_heading(f"1. {section_title or 'Executive Summary'}", level=1)

    total_requirements = coverage_summary.get("total_requirements", 0)
    coverage_rate = coverage_summary.get("coverage_rate", 0) * 100

    status_counts = fit_gap_summary.get("status_counts", {})
    risk_counts = fit_gap_summary.get("risk_counts", {})

    doc.add_paragraph(
        f"The assessment analyzed {total_requirements} extracted business requirements "
        f"and evaluated their coverage against SAP standard Scope Items. "
        f"The current estimated requirement coverage rate is {coverage_rate:.1f}%."
    )

    doc.add_paragraph(
        f"The fit-gap analysis identified {status_counts.get('FIT_TO_STANDARD', 0)} requirements "
        f"as fit-to-standard, {status_counts.get('CONFIGURATION_REQUIRED', 0)} as requiring configuration, "
        f"{status_counts.get('INTEGRATION_REQUIRED', 0)} as requiring integration, "
        f"{status_counts.get('EXTENSION_REQUIRED', 0)} as requiring extension, and "
        f"{status_counts.get('MANUAL_REVIEW', 0) + status_counts.get('UNCOVERED', 0)} as requiring manual review or clarification."
    )

    doc.add_paragraph(
        f"The estimated total implementation effort for accepted and optional Scope Items is "
        f"{phase_summary.get('Total', 0)} consultant-days."
    )

    doc.add_paragraph(
        f"Risk summary: LOW={risk_counts.get('LOW', 0)}, "
        f"MEDIUM={risk_counts.get('MEDIUM', 0)}, HIGH={risk_counts.get('HIGH', 0)}."
    )


def add_requirement_coverage_section(
    doc: Document,
    coverage_summary: dict[str, Any],
    coverage_rows: list[dict[str, Any]],
    section_title: str | None = None,
) -> None:
    doc.add_heading(f"2. {section_title or 'Requirement Coverage Analysis'}", level=1)

    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"

    set_header_cells(
        table.rows[0].cells,
        ["Total", "Covered", "Partially Covered", "Weak", "Uncovered"],
    )

    row = table.add_row().cells
    row[0].text = str(coverage_summary.get("total_requirements", 0))
    row[1].text = str(coverage_summary.get("covered", 0))
    row[2].text = str(coverage_summary.get("partially_covered", 0))
    row[3].text = str(coverage_summary.get("weak", 0))
    row[4].text = str(coverage_summary.get("uncovered", 0))

    doc.add_paragraph("")

    doc.add_heading("Coverage Matrix - Top Requirements", level=2)

    coverage_rows_limited = coverage_rows[:30]

    table = doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"

    set_header_cells(
        table.rows[0].cells,
        [
            "Requirement",
            "Business Area",
            "Requirement Text",
            "Best Scope Item",
            "Score",
            "Coverage",
        ],
    )

    for row_data in coverage_rows_limited:
        cells = table.add_row().cells
        cells[0].text = str(row_data.get("requirement_code") or "")
        cells[1].text = str(row_data.get("business_area") or "")
        cells[2].text = truncate(row_data.get("requirement_text"), 180)
        cells[3].text = format_scope_item(
            row_data.get("best_scope_item_code"),
            row_data.get("best_scope_item_title"),
        )
        cells[4].text = str(row_data.get("best_score") or "")
        cells[5].text = str(row_data.get("coverage_status") or "")


def add_fit_gap_section(
    doc: Document,
    fit_gap_summary: dict[str, Any],
    fit_gap_rows: list[dict[str, Any]],
    section_title: str | None = None,
) -> None:
    doc.add_heading(
        f"3. {section_title or 'Fit-to-Standard / Fit-Gap Assessment'}", level=1
    )

    status_counts = fit_gap_summary.get("status_counts", {})

    table = doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"

    set_header_cells(
        table.rows[0].cells,
        [
            "Fit to Standard",
            "Configuration",
            "Integration",
            "Extension",
            "Manual Review",
            "Uncovered",
        ],
    )

    row = table.add_row().cells
    row[0].text = str(status_counts.get("FIT_TO_STANDARD", 0))
    row[1].text = str(status_counts.get("CONFIGURATION_REQUIRED", 0))
    row[2].text = str(status_counts.get("INTEGRATION_REQUIRED", 0))
    row[3].text = str(status_counts.get("EXTENSION_REQUIRED", 0))
    row[4].text = str(status_counts.get("MANUAL_REVIEW", 0))
    row[5].text = str(status_counts.get("UNCOVERED", 0))

    doc.add_paragraph("")

    high_risk_rows = [row for row in fit_gap_rows if row.get("risk_level") == "HIGH"]

    doc.add_heading("High Risk / Manual Review Items", level=2)

    if not high_risk_rows:
        doc.add_paragraph("No high-risk requirements were identified.")
        return

    table = doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"

    set_header_cells(
        table.rows[0].cells,
        [
            "Requirement",
            "Business Area",
            "Requirement Text",
            "Fit-Gap",
            "Risk",
            "Recommended Action",
        ],
    )

    for row_data in high_risk_rows[:30]:
        cells = table.add_row().cells
        cells[0].text = str(row_data.get("requirement_code") or "")
        cells[1].text = str(row_data.get("business_area") or "")
        cells[2].text = truncate(row_data.get("requirement_text"), 160)
        cells[3].text = str(row_data.get("fit_gap_status") or "")
        cells[4].text = str(row_data.get("risk_level") or "")
        cells[5].text = truncate(row_data.get("recommended_action"), 180)


def add_scope_item_section(
    doc: Document,
    recommendation_candidates: list[dict[str, Any]],
    section_title: str | None = None,
) -> None:
    doc.add_heading(f"4. {section_title or 'Recommended Scope Items'}", level=1)

    included = [
        c
        for c in recommendation_candidates
        if c.get("review_status") in ["ACCEPTED", "OPTIONAL"]
    ]

    if not included:
        doc.add_paragraph("No accepted or optional Scope Items were found.")
        return

    table = doc.add_table(rows=1, cols=7)
    table.style = "Table Grid"

    set_header_cells(
        table.rows[0].cells,
        [
            "Scope Item",
            "Title",
            "Status",
            "Score",
            "Matched Intents",
            "Complexity",
            "Comment",
        ],
    )

    for item in included[:80]:
        cells = table.add_row().cells
        cells[0].text = str(item.get("scope_item_code") or "")
        cells[1].text = str(item.get("title") or "")
        cells[2].text = str(item.get("review_status") or "")
        cells[3].text = str(item.get("final_score") or "")
        cells[4].text = truncate(item.get("matched_intents"), 100)
        cells[5].text = str(item.get("complexity_override") or "")
        cells[6].text = truncate(item.get("consultant_comment"), 120)


def add_estimation_section(
    doc: Document,
    estimates: list[dict[str, Any]],
    workstream_summary: list[dict[str, Any]],
    phase_summary: dict[str, float],
    section_title: str | None = None,
) -> None:
    doc.add_heading(f"5. {section_title or 'Effort Estimation'}", level=1)

    doc.add_heading("Effort by Phase", level=2)

    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"

    set_header_cells(
        table.rows[0].cells,
        ["Explore", "Realize", "Test", "Deploy", "Total"],
    )

    row = table.add_row().cells
    row[0].text = str(phase_summary.get("Explore", 0))
    row[1].text = str(phase_summary.get("Realize", 0))
    row[2].text = str(phase_summary.get("Test", 0))
    row[3].text = str(phase_summary.get("Deploy", 0))
    row[4].text = str(phase_summary.get("Total", 0))

    doc.add_paragraph("")

    doc.add_heading("Effort by Workstream", level=2)

    if workstream_summary:
        table = doc.add_table(rows=1, cols=6)
        table.style = "Table Grid"

        set_header_cells(
            table.rows[0].cells,
            ["Workstream", "Scope Items", "Explore", "Realize", "Test", "Total"],
        )

        for row_data in workstream_summary:
            cells = table.add_row().cells
            cells[0].text = str(row_data.get("workstream") or "")
            cells[1].text = str(row_data.get("scope_item_count") or "")
            cells[2].text = str(row_data.get("effort_explore") or "")
            cells[3].text = str(row_data.get("effort_realize") or "")
            cells[4].text = str(row_data.get("effort_test") or "")
            cells[5].text = str(row_data.get("effort_total") or "")

    doc.add_paragraph("")

    doc.add_heading("Scope Item Estimate Detail", level=2)

    if estimates:
        table = doc.add_table(rows=1, cols=7)
        table.style = "Table Grid"

        set_header_cells(
            table.rows[0].cells,
            [
                "Scope Item",
                "Title",
                "Workstream",
                "Complexity",
                "Explore",
                "Realize",
                "Total",
            ],
        )

        for row_data in estimates[:80]:
            cells = table.add_row().cells
            cells[0].text = str(row_data.get("scope_item_code") or "")
            cells[1].text = str(row_data.get("title") or "")
            cells[2].text = str(row_data.get("workstream") or "")
            cells[3].text = str(row_data.get("complexity_class") or "")
            cells[4].text = str(row_data.get("effort_explore") or "")
            cells[5].text = str(row_data.get("effort_realize") or "")
            cells[6].text = str(row_data.get("effort_total") or "")


def add_assumptions_and_exclusions_section(
    doc: Document,
    recommendation_candidates: list[dict[str, Any]],
    section_title: str | None = None,
) -> None:
    doc.add_heading(
        f"6. {section_title or 'Assumptions, Exclusions, and Consultant Notes'}",
        level=1,
    )

    assumptions = collect_unique_values(recommendation_candidates, "assumptions")
    exclusions = collect_unique_values(recommendation_candidates, "exclusions")
    comments = collect_unique_values(recommendation_candidates, "consultant_comment")

    doc.add_heading("Assumptions", level=2)
    add_bullet_list(doc, assumptions or ["No explicit assumptions captured."])

    doc.add_heading("Exclusions", level=2)
    add_bullet_list(doc, exclusions or ["No explicit exclusions captured."])

    doc.add_heading("Consultant Notes", level=2)
    add_bullet_list(doc, comments or ["No explicit consultant notes captured."])


def add_appendix_section(
    doc: Document,
    coverage_rows: list[dict[str, Any]],
    fit_gap_rows: list[dict[str, Any]],
    section_title: str | None = None,
    template: dict | None = None,
) -> None:
    doc.add_heading("7. Appendix", level=1)

    doc.add_paragraph(
        "This report was generated from extracted business requirements, SAP Scope Item matching results, "
        "coverage analysis, fit-gap classification, consultant review decisions, and estimation rules."
    )

    doc.add_paragraph(
        "Coverage and fit-gap classifications are decision-support outputs and should be validated "
        "by SAP functional consultants and solution architects before final proposal submission."
    )

    disclaimer = (template or {}).get("disclaimer_text")

    if disclaimer:
        doc.add_heading("Disclaimer", level=2)
        doc.add_paragraph(disclaimer)


def add_key_value_row(table, key: str, value: Any) -> None:
    row = table.add_row().cells
    row[0].text = key
    row[1].text = str(value or "")


def set_header_cells(cells, headers: list[str]) -> None:
    for cell, header in zip(cells, headers):
        cell.text = header
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True


def add_bullet_list(doc: Document, values: list[str]) -> None:
    for value in values:
        doc.add_paragraph(str(value), style="List Bullet")


def collect_unique_values(rows: list[dict[str, Any]], field_name: str) -> list[str]:
    seen = set()
    result = []

    for row in rows:
        value = row.get(field_name)

        if not value:
            continue

        value = str(value).strip()

        if not value:
            continue

        key = value.lower()

        if key not in seen:
            seen.add(key)
            result.append(value)

    return result


def truncate(value: Any, max_len: int = 120) -> str:
    if value is None:
        return ""

    text = str(value).strip()

    if len(text) <= max_len:
        return text

    return text[: max_len - 3] + "..."


def format_scope_item(code: Any, title: Any) -> str:
    if code and title:
        return f"{code} - {title}"

    if code:
        return str(code)

    return ""


def add_template_intro(doc: Document, section: dict[str, Any]) -> None:
    intro = section.get("intro_text")

    if intro:
        paragraph = doc.add_paragraph(str(intro))
        paragraph.style = doc.styles["Normal"]
