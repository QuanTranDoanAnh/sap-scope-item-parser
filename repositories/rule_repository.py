from typing import Any

from db.supabase_client import get_supabase_client


class RuleRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def list_rule_sets(self) -> list[dict[str, Any]]:
        result = (
            self.client.table("rule_sets")
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )
        return result.data or []

    def get_active_rule_set(self) -> dict[str, Any] | None:
        result = (
            self.client.table("rule_sets")
            .select("*")
            .eq("is_active", True)
            .limit(1)
            .execute()
        )
        rows = result.data or []
        return rows[0] if rows else None

    def create_rule_set(
        self,
        rule_set_name: str,
        description: str | None = None,
        created_by: str | None = None,
        is_active: bool = False,
    ) -> str:
        result = (
            self.client.table("rule_sets")
            .insert(
                {
                    "rule_set_name": rule_set_name,
                    "description": description,
                    "created_by": created_by,
                    "is_active": is_active,
                }
            )
            .execute()
        )

        if not result.data:
            raise RuntimeError("Failed to create rule set.")

        return result.data[0]["id"]

    def activate_rule_set(self, rule_set_id: str) -> None:
        self.client.table("rule_sets").update({"is_active": False}).neq(
            "id", rule_set_id
        ).execute()

        self.client.table("rule_sets").update({"is_active": True}).eq(
            "id", rule_set_id
        ).execute()

    def get_coverage_thresholds(
        self,
        rule_set_id: str | None = None,
    ) -> dict[str, Any]:
        rule_set_id = rule_set_id or self._get_active_rule_set_id()

        result = (
            self.client.table("coverage_threshold_rules")
            .select("*")
            .eq("rule_set_id", rule_set_id)
            .limit(1)
            .execute()
        )

        rows = result.data or []

        if not rows:
            return {
                "covered_threshold": 0.60,
                "partially_covered_threshold": 0.45,
                "weak_threshold": 0.25,
                "use_rank_gap": True,
                "rank_gap_threshold": 0.08,
                "evidence_bonus_enabled": True,
            }

        return rows[0]

    def upsert_coverage_thresholds(
        self,
        rule_set_id: str,
        covered_threshold: float,
        partially_covered_threshold: float,
        weak_threshold: float,
        use_rank_gap: bool,
        rank_gap_threshold: float,
        evidence_bonus_enabled: bool,
    ) -> None:
        existing = (
            self.client.table("coverage_threshold_rules")
            .select("id")
            .eq("rule_set_id", rule_set_id)
            .limit(1)
            .execute()
        )

        payload = {
            "rule_set_id": rule_set_id,
            "covered_threshold": covered_threshold,
            "partially_covered_threshold": partially_covered_threshold,
            "weak_threshold": weak_threshold,
            "use_rank_gap": use_rank_gap,
            "rank_gap_threshold": rank_gap_threshold,
            "evidence_bonus_enabled": evidence_bonus_enabled,
        }

        rows = existing.data or []

        if rows:
            self.client.table("coverage_threshold_rules").update(payload).eq(
                "id", rows[0]["id"]
            ).execute()
        else:
            self.client.table("coverage_threshold_rules").insert(payload).execute()

    def list_fit_gap_keywords(
        self,
        rule_set_id: str | None = None,
    ) -> list[dict[str, Any]]:
        rule_set_id = rule_set_id or self._get_active_rule_set_id()

        result = (
            self.client.table("fit_gap_keyword_rules")
            .select("*")
            .eq("rule_set_id", rule_set_id)
            .order("category")
            .order("keyword")
            .execute()
        )

        return result.data or []

    def add_fit_gap_keyword(
        self,
        rule_set_id: str,
        category: str,
        keyword: str,
        weight: float = 1.0,
        is_active: bool = True,
    ) -> None:
        self.client.table("fit_gap_keyword_rules").insert(
            {
                "rule_set_id": rule_set_id,
                "category": category,
                "keyword": keyword.strip().lower(),
                "weight": weight,
                "is_active": is_active,
            }
        ).execute()

    def update_fit_gap_keyword(
        self,
        keyword_rule_id: str,
        category: str,
        keyword: str,
        weight: float,
        is_active: bool,
    ) -> None:
        self.client.table("fit_gap_keyword_rules").update(
            {
                "category": category,
                "keyword": keyword.strip().lower(),
                "weight": weight,
                "is_active": is_active,
            }
        ).eq("id", keyword_rule_id).execute()

    def delete_fit_gap_keyword(self, keyword_rule_id: str) -> None:
        self.client.table("fit_gap_keyword_rules").delete().eq(
            "id", keyword_rule_id
        ).execute()

    def get_keywords_by_category(
        self,
        rule_set_id: str | None = None,
    ) -> dict[str, list[str]]:
        rows = self.list_fit_gap_keywords(rule_set_id)

        grouped: dict[str, list[str]] = {
            "INTEGRATION": [],
            "EXTENSION": [],
            "CONFIGURATION": [],
            "HIGH_RISK": [],
        }

        for row in rows:
            if not row.get("is_active"):
                continue

            category = row.get("category")
            keyword = row.get("keyword")

            if category and keyword:
                grouped.setdefault(category, []).append(keyword)

        return grouped

    def list_effort_profiles(
        self,
        rule_set_id: str | None = None,
    ) -> list[dict[str, Any]]:
        rule_set_id = rule_set_id or self._get_active_rule_set_id()

        result = (
            self.client.table("effort_profile_rules")
            .select("*")
            .eq("rule_set_id", rule_set_id)
            .order("complexity_class")
            .execute()
        )

        return result.data or []

    def upsert_effort_profile(
        self,
        rule_set_id: str,
        complexity_class: str,
        effort_explore: float,
        effort_realize: float,
        effort_test: float,
        effort_deploy: float,
    ) -> None:
        existing = (
            self.client.table("effort_profile_rules")
            .select("id")
            .eq("rule_set_id", rule_set_id)
            .eq("complexity_class", complexity_class)
            .limit(1)
            .execute()
        )

        payload = {
            "rule_set_id": rule_set_id,
            "complexity_class": complexity_class,
            "effort_explore": effort_explore,
            "effort_realize": effort_realize,
            "effort_test": effort_test,
            "effort_deploy": effort_deploy,
        }

        rows = existing.data or []

        if rows:
            self.client.table("effort_profile_rules").update(payload).eq(
                "id", rows[0]["id"]
            ).execute()
        else:
            self.client.table("effort_profile_rules").insert(payload).execute()

    def get_effort_profile_map(
        self,
        rule_set_id: str | None = None,
    ) -> dict[str, dict[str, float]]:
        rows = self.list_effort_profiles(rule_set_id)

        result: dict[str, dict[str, float]] = {}

        for row in rows:
            complexity = row.get("complexity_class")

            if not complexity:
                continue

            result[complexity] = {
                "explore": float(row.get("effort_explore") or 0),
                "realize": float(row.get("effort_realize") or 0),
                "test": float(row.get("effort_test") or 0),
                "deploy": float(row.get("effort_deploy") or 0),
            }

        return result

    def _get_active_rule_set_id(self) -> str:
        active = self.get_active_rule_set()

        if not active:
            raise RuntimeError("No active rule set found.")

        return active["id"]
