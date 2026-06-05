from db.supabase_client import get_supabase_client


class LexicalMatchingService:
    def __init__(self):
        self.client = get_supabase_client()

    def search_scope_items(
        self,
        requirement_text: str,
        limit: int = 20,
    ) -> list[dict]:
        """
        MVP lexical recall layer.

        This intentionally uses simple ilike matching first.
        Later we can replace it with PostgreSQL full-text search.
        """

        requirement_lower = requirement_text.lower()

        terms = self._extract_search_terms(requirement_lower)

        if not terms:
            return []

        results_by_code: dict[str, dict] = {}

        for term in terms:
            # Search scope item title / purpose
            scope_result = (
                self.client.table("scope_items")
                .select("scope_item_code,title,country,release_version,purpose")
                .or_(f"title.ilike.%{term}%,purpose.ilike.%{term}%")
                .limit(limit)
                .execute()
            )

            for row in scope_result.data or []:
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
                    }

                title = (row.get("title") or "").lower()
                purpose = (row.get("purpose") or "").lower()

                if term in title:
                    results_by_code[code]["Lexical Score"] += 0.35
                elif term in purpose:
                    results_by_code[code]["Lexical Score"] += 0.20
                else:
                    results_by_code[code]["Lexical Score"] += 0.10

            # Search chunks
            chunk_result = (
                self.client.table("scope_item_chunks")
                .select(
                    "scope_item_code,title,country,release_version,chunk_type,chunk_text,source_file_name,document_type"
                )
                .ilike("chunk_text", f"%{term}%")
                .limit(limit)
                .execute()
            )

            for row in chunk_result.data or []:
                code = row["scope_item_code"]
                if code not in results_by_code:
                    results_by_code[code] = {
                        "Scope Item ID": code,
                        "Title": row.get("title"),
                        "Country": row.get("country"),
                        "Release": row.get("release_version"),
                        "Lexical Score": 0.0,
                        "Lexical Evidence": row.get("chunk_text", "")[:600],
                        "Best Chunk Type": row.get("chunk_type"),
                        "Source File": row.get("source_file_name"),
                        "Document Type": row.get("document_type"),
                    }

                chunk_type = row.get("chunk_type") or ""

                if chunk_type in ["SCOPE_SUMMARY", "PURPOSE", "PROCESS_STEPS"]:
                    results_by_code[code]["Lexical Score"] += 0.25
                else:
                    results_by_code[code]["Lexical Score"] += 0.12

        rows = list(results_by_code.values())

        for row in rows:
            row["Lexical Score"] = min(row["Lexical Score"], 1.0)

        return sorted(
            rows,
            key=lambda x: x["Lexical Score"],
            reverse=True,
        )[:limit]

    def _extract_search_terms(self, requirement_lower: str) -> list[str]:
        priority_terms = [
            "intercompany",
            "intercompany sales",
            "intercompany sales order",
            "sales order processing",
            "intercompany invoice",
            "customer invoice",
            "accounts payable",
            "ap accounting",
            "accounting document",
            "goods issue",
            "outbound delivery",
            "billing",
            "idoc",
            "invoice receipt",
            "affiliate company",
            "company code",
            "different country",
            "shipping",
            "delivering company",
            "selling company",
            "ordering company",
        ]

        terms = []

        for term in priority_terms:
            if term in requirement_lower:
                terms.append(term)

        # Important fallback: if the requirement says intercompany,
        # force recall of all chunks/titles containing intercompany.
        if "intercompany" in requirement_lower and "intercompany" not in terms:
            terms.append("intercompany")

        fallback_words = [
            "sales",
            "delivery",
            "invoice",
            "billing",
            "accounting",
            "customer",
            "supplier",
            "company",
        ]

        for word in fallback_words:
            if word in requirement_lower and word not in terms:
                terms.append(word)

        return terms[:15]

    def search_by_title_keywords(
        self,
        requirement_text: str,
        limit: int = 20,
    ) -> list[dict]:
        requirement_lower = requirement_text.lower()

        title_terms = []

        if "intercompany" in requirement_lower:
            title_terms.append("intercompany")

        if "sales order" in requirement_lower:
            title_terms.append("sales order")

        if "stock transfer" in requirement_lower:
            title_terms.append("stock transfer")

        if "procurement" in requirement_lower or "purchase order" in requirement_lower:
            title_terms.append("procure")
            title_terms.append("purchase")

        if not title_terms:
            return []

        results_by_code = {}

        for term in title_terms:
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
