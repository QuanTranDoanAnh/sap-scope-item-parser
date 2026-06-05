from db.supabase_client import get_supabase_client
from config.sap_business_intents import (
    collect_lexical_terms,
    collect_title_terms,
)


class LexicalMatchingService:
    def __init__(self):
        self.client = get_supabase_client()

    def search_scope_items(
        self,
        requirement_text: str,
        limit: int = 20,
    ) -> list[dict]:
        terms = collect_lexical_terms(requirement_text)

        if not terms:
            return []

        results_by_code: dict[str, dict] = {}

        for term in terms[:15]:
            self._search_scope_items_by_term(
                term=term,
                results_by_code=results_by_code,
                limit=limit,
            )

            self._search_chunks_by_term(
                term=term,
                results_by_code=results_by_code,
                limit=limit,
            )

        rows = list(results_by_code.values())

        for row in rows:
            row["Lexical Score"] = min(row["Lexical Score"], 1.0)

        return sorted(
            rows,
            key=lambda x: x["Lexical Score"],
            reverse=True,
        )[:limit]

    def search_by_title_keywords(
        self,
        requirement_text: str,
        limit: int = 20,
    ) -> list[dict]:
        terms = collect_title_terms(requirement_text)

        if not terms:
            return []

        results_by_code: dict[str, dict] = {}

        for term in terms[:10]:
            result = (
                self.client.table("scope_items")
                .select("scope_item_code,title,country,release_version,purpose")
                .ilike("title", f"%{term}%")
                .limit(limit)
                .execute()
            )

            for row in result.data or []:
                code = row["scope_item_code"]

                if code not in results_by_code:
                    results_by_code[code] = {
                        "Scope Item ID": code,
                        "Title": row.get("title"),
                        "Country": row.get("country"),
                        "Release": row.get("release_version"),
                        "Lexical Score": 0.0,
                        "Lexical Evidence": row.get("purpose")
                        or row.get("title")
                        or "",
                        "Best Chunk Type": "TITLE",
                        "Source File": None,
                        "Document Type": None,
                    }

                results_by_code[code]["Lexical Score"] += 0.40

        rows = list(results_by_code.values())

        for row in rows:
            row["Lexical Score"] = min(row["Lexical Score"], 1.0)

        return sorted(
            rows,
            key=lambda x: x["Lexical Score"],
            reverse=True,
        )[:limit]

    def _search_scope_items_by_term(
        self,
        term: str,
        results_by_code: dict[str, dict],
        limit: int,
    ) -> None:
        result = (
            self.client.table("scope_items")
            .select("scope_item_code,title,country,release_version,purpose")
            .or_(f"title.ilike.%{term}%,purpose.ilike.%{term}%")
            .limit(limit)
            .execute()
        )

        for row in result.data or []:
            code = row["scope_item_code"]
            title = row.get("title") or ""
            purpose = row.get("purpose") or ""

            if code not in results_by_code:
                results_by_code[code] = {
                    "Scope Item ID": code,
                    "Title": title,
                    "Country": row.get("country"),
                    "Release": row.get("release_version"),
                    "Lexical Score": 0.0,
                    "Lexical Evidence": purpose or title,
                    "Best Chunk Type": "TITLE_PURPOSE",
                    "Source File": None,
                    "Document Type": None,
                }

            title_lower = title.lower()
            purpose_lower = purpose.lower()

            if term in title_lower:
                results_by_code[code]["Lexical Score"] += 0.35
            elif term in purpose_lower:
                results_by_code[code]["Lexical Score"] += 0.20
            else:
                results_by_code[code]["Lexical Score"] += 0.10

    def _search_chunks_by_term(
        self,
        term: str,
        results_by_code: dict[str, dict],
        limit: int,
    ) -> None:
        result = (
            self.client.table("scope_item_chunks")
            .select(
                "scope_item_code,title,country,release_version,chunk_type,chunk_text,source_file_name,document_type"
            )
            .ilike("chunk_text", f"%{term}%")
            .limit(limit)
            .execute()
        )

        for row in result.data or []:
            code = row["scope_item_code"]
            chunk_type = row.get("chunk_type") or ""

            if code not in results_by_code:
                results_by_code[code] = {
                    "Scope Item ID": code,
                    "Title": row.get("title"),
                    "Country": row.get("country"),
                    "Release": row.get("release_version"),
                    "Lexical Score": 0.0,
                    "Lexical Evidence": row.get("chunk_text", "")[:800],
                    "Best Chunk Type": chunk_type,
                    "Source File": row.get("source_file_name"),
                    "Document Type": row.get("document_type"),
                }

            if chunk_type in ["SCOPE_SUMMARY", "PURPOSE", "PROCESS_STEPS"]:
                results_by_code[code]["Lexical Score"] += 0.25
            else:
                results_by_code[code]["Lexical Score"] += 0.12
