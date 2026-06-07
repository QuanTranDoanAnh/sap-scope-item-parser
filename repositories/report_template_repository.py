from typing import Any

from db.supabase_client import get_supabase_client


class ReportTemplateRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def list_templates(self) -> list[dict[str, Any]]:
        result = (
            self.client.table("report_templates")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []

    def get_active_template(self) -> dict[str, Any] | None:
        result = (
            self.client.table("report_templates")
            .select("*")
            .eq("is_active", True)
            .limit(1)
            .execute()
        )

        rows = result.data or []
        return rows[0] if rows else None

    def get_template(self, template_id: str) -> dict[str, Any] | None:
        result = (
            self.client.table("report_templates")
            .select("*")
            .eq("id", template_id)
            .single()
            .execute()
        )
        return result.data

    def list_template_sections(self, template_id: str) -> list[dict[str, Any]]:
        result = (
            self.client.table("report_template_sections")
            .select("*")
            .eq("template_id", template_id)
            .order("section_order")
            .execute()
        )
        return result.data or []

    def get_active_template_with_sections(self) -> dict[str, Any]:
        template = self.get_active_template()

        if not template:
            return self.default_template_with_sections()

        sections = self.list_template_sections(template["id"])

        return {
            "template": template,
            "sections": sections,
        }

    def create_template(
        self,
        template_name: str,
        description: str | None = None,
        company_name: str | None = None,
        report_title: str | None = None,
        report_subtitle: str | None = None,
        primary_color_hex: str = "#1F4E79",
        footer_text: str | None = None,
        disclaimer_text: str | None = None,
        created_by: str | None = None,
        is_active: bool = False,
    ) -> str:
        result = (
            self.client.table("report_templates")
            .insert(
                {
                    "template_name": template_name,
                    "description": description,
                    "company_name": company_name,
                    "report_title": report_title,
                    "report_subtitle": report_subtitle,
                    "primary_color_hex": primary_color_hex,
                    "footer_text": footer_text,
                    "disclaimer_text": disclaimer_text,
                    "created_by": created_by,
                    "is_active": is_active,
                }
            )
            .execute()
        )

        if not result.data:
            raise RuntimeError("Failed to create report template.")

        return result.data[0]["id"]

    def activate_template(self, template_id: str) -> None:
        (
            self.client.table("report_templates")
            .update({"is_active": False})
            .neq("id", template_id)
            .execute()
        )

        (
            self.client.table("report_templates")
            .update({"is_active": True})
            .eq("id", template_id)
            .execute()
        )

    def update_template(
        self,
        template_id: str,
        template_name: str,
        description: str | None,
        company_name: str | None,
        report_title: str | None,
        report_subtitle: str | None,
        primary_color_hex: str,
        footer_text: str | None,
        disclaimer_text: str | None,
    ) -> None:
        (
            self.client.table("report_templates")
            .update(
                {
                    "template_name": template_name,
                    "description": description,
                    "company_name": company_name,
                    "report_title": report_title,
                    "report_subtitle": report_subtitle,
                    "primary_color_hex": primary_color_hex,
                    "footer_text": footer_text,
                    "disclaimer_text": disclaimer_text,
                }
            )
            .eq("id", template_id)
            .execute()
        )

    def upsert_section(
        self,
        template_id: str,
        section_key: str,
        section_title: str,
        section_order: int,
        is_enabled: bool,
        intro_text: str | None,
    ) -> None:
        existing = (
            self.client.table("report_template_sections")
            .select("id")
            .eq("template_id", template_id)
            .eq("section_key", section_key)
            .limit(1)
            .execute()
        )

        payload = {
            "template_id": template_id,
            "section_key": section_key,
            "section_title": section_title,
            "section_order": section_order,
            "is_enabled": is_enabled,
            "intro_text": intro_text,
        }

        rows = existing.data or []

        if rows:
            (
                self.client.table("report_template_sections")
                .update(payload)
                .eq("id", rows[0]["id"])
                .execute()
            )
        else:
            (self.client.table("report_template_sections").insert(payload).execute())

    def default_template_with_sections(self) -> dict[str, Any]:
        template = {
            "template_name": "Fallback Default Template",
            "company_name": "Your Company",
            "report_title": "SAP Scope and Fit-Gap Assessment Report",
            "report_subtitle": "Generated from SAP Scope Item Parser / Presales Scoping Assistant",
            "primary_color_hex": "#1F4E79",
            "footer_text": "Confidential - For assessment and proposal preparation only",
            "disclaimer_text": (
                "This report is generated based on extracted requirements, Scope Item matching, "
                "consultant review, and configurable rules. Validate before final proposal submission."
            ),
        }

        sections = [
            {
                "section_key": "EXECUTIVE_SUMMARY",
                "section_title": "Executive Summary",
                "section_order": 1,
                "is_enabled": True,
                "intro_text": "",
            },
            {
                "section_key": "COVERAGE_ANALYSIS",
                "section_title": "Requirement Coverage Analysis",
                "section_order": 2,
                "is_enabled": True,
                "intro_text": "",
            },
            {
                "section_key": "FIT_GAP",
                "section_title": "Fit-to-Standard / Fit-Gap Assessment",
                "section_order": 3,
                "is_enabled": True,
                "intro_text": "",
            },
            {
                "section_key": "RECOMMENDED_SCOPE",
                "section_title": "Recommended Scope Items",
                "section_order": 4,
                "is_enabled": True,
                "intro_text": "",
            },
            {
                "section_key": "EFFORT_ESTIMATION",
                "section_title": "Effort Estimation",
                "section_order": 5,
                "is_enabled": True,
                "intro_text": "",
            },
            {
                "section_key": "ASSUMPTIONS_EXCLUSIONS",
                "section_title": "Assumptions, Exclusions, and Consultant Notes",
                "section_order": 6,
                "is_enabled": True,
                "intro_text": "",
            },
            {
                "section_key": "APPENDIX",
                "section_title": "Appendix",
                "section_order": 7,
                "is_enabled": True,
                "intro_text": "",
            },
        ]

        return {
            "template": template,
            "sections": sections,
        }
