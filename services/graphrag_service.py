from config.sap_business_intents import calculate_intent_rule_boost
from services.lexical_matching_service import LexicalMatchingService
from services.semantic_matching_service import SemanticMatchingService
from services.graph_expansion_service import GraphExpansionService
from services.llm_explanation_service import LLMExplanationService


class GraphRAGService:
    def __init__(self):
        self.semantic_service = SemanticMatchingService()
        self.lexical_service = LexicalMatchingService()
        self.graph_service = GraphExpansionService()
        self.explanation_service = LLMExplanationService()

    def close(self) -> None:
        self.graph_service.close()

    def calculate_rule_boost(requirement_text: str, candidate: dict) -> float:
        requirement = requirement_text.lower()
        title = (candidate.get("Title") or "").lower()
        evidence = (candidate.get("Best Evidence") or "").lower()
        combined = title + " " + evidence

        boost = 0.0

        intercompany_terms = [
            "intercompany",
            "affiliate",
            "company code",
            "another company",
            "different country",
            "supplying company",
            "ordering company",
        ]

        billing_terms = [
            "customer invoice",
            "intercompany invoice",
            "billing",
            "ap accounting",
            "accounts payable",
            "journal entry",
        ]

        logistics_terms = [
            "sales order",
            "delivery",
            "goods issue",
            "ship",
            "shipping",
            "outbound delivery",
        ]

        if (
            any(term in requirement for term in intercompany_terms)
            and "intercompany" in combined
        ):
            boost += 0.12

        if any(term in requirement for term in billing_terms) and any(
            term in combined for term in billing_terms
        ):
            boost += 0.08

        if any(term in requirement for term in logistics_terms) and any(
            term in combined for term in logistics_terms
        ):
            boost += 0.05

        return min(boost, 0.20)

    def match_requirements(
        self,
        requirement_text: str,
        semantic_match_count: int = 30,
        top_scope_items: int = 10,
        generate_explanations: bool = False,
    ) -> dict:
        chunk_rows = self.semantic_service.search(
            requirement_text=requirement_text,
            match_count=semantic_match_count,
        )

        semantic_candidates = self.semantic_service.aggregate_by_scope_item(chunk_rows)

        lexical_candidates = self.lexical_service.search_scope_items(
            requirement_text=requirement_text,
            limit=top_scope_items * 3,
        )

        title_candidates = self.lexical_service.search_by_title_keywords(
            requirement_text=requirement_text,
            limit=top_scope_items * 3,
        )

        candidate_map: dict[str, dict] = {}

        # Add semantic candidates
        for candidate in semantic_candidates:
            scope_id = candidate["Scope Item ID"]

            candidate_map[scope_id] = {
                **candidate,
                "Semantic Score": candidate.get("Best Similarity", 0.0),
                "Lexical Score": 0.0,
                "Recall Source": "SEMANTIC",
            }

        # Add or enrich lexical candidates
        for lexical in lexical_candidates:
            scope_id = lexical["Scope Item ID"]

            if scope_id in candidate_map:
                candidate_map[scope_id]["Lexical Score"] = lexical.get(
                    "Lexical Score", 0.0
                )
                candidate_map[scope_id]["Recall Source"] = "SEMANTIC+LEXICAL"
            else:
                candidate_map[scope_id] = {
                    "Scope Item ID": scope_id,
                    "Title": lexical.get("Title"),
                    "Country": lexical.get("Country"),
                    "Release": lexical.get("Release"),
                    "Best Similarity": 0.0,
                    "Semantic Score": 0.0,
                    "Lexical Score": lexical.get("Lexical Score", 0.0),
                    "Average Top Matches": 0.0,
                    "Matched Chunks": 0,
                    "Best Chunk Type": lexical.get("Best Chunk Type", "LEXICAL"),
                    "Best Evidence": lexical.get("Lexical Evidence", ""),
                    "Source File": lexical.get("Source File"),
                    "Document Type": lexical.get("Document Type"),
                    "Recall Source": "LEXICAL",
                }

        # Add or enrich title-recall candidates
        for title_candidate in title_candidates:
            scope_id = title_candidate["Scope Item ID"]

            if scope_id in candidate_map:
                candidate_map[scope_id]["Lexical Score"] = max(
                    candidate_map[scope_id].get("Lexical Score", 0.0),
                    title_candidate.get("Lexical Score", 0.0),
                )
                candidate_map[scope_id]["Recall Source"] = (
                    candidate_map[scope_id].get("Recall Source", "") + "+TITLE"
                )
            else:
                candidate_map[scope_id] = {
                    "Scope Item ID": scope_id,
                    "Title": title_candidate.get("Title"),
                    "Country": title_candidate.get("Country"),
                    "Release": title_candidate.get("Release"),
                    "Best Similarity": 0.0,
                    "Semantic Score": 0.0,
                    "Lexical Score": title_candidate.get("Lexical Score", 0.0),
                    "Average Top Matches": 0.0,
                    "Matched Chunks": 0,
                    "Best Chunk Type": title_candidate.get("Best Chunk Type", "TITLE"),
                    "Best Evidence": title_candidate.get("Lexical Evidence", ""),
                    "Source File": title_candidate.get("Source File"),
                    "Document Type": title_candidate.get("Document Type"),
                    "Recall Source": "TITLE",
                }

        all_candidates = list(candidate_map.values())

        # Keep more candidates before graph expansion.
        all_candidates = sorted(
            all_candidates,
            key=lambda x: (
                x.get("Semantic Score", 0.0),
                x.get("Lexical Score", 0.0),
            ),
            reverse=True,
        )

        semantic_candidates = all_candidates[: max(top_scope_items * 4, 20)]

        enriched_candidates = []

        for candidate in semantic_candidates:
            scope_item_code = candidate["Scope Item ID"]

            expansion = self.graph_service.expand_scope_item(scope_item_code)
            related_scope_items = self.graph_service.find_related_scope_items(
                scope_item_code,
                limit=10,
            )

            graph_score = self.graph_service.calculate_graph_score(
                expansion,
                requirement_text,
            )

            semantic_score = candidate.get(
                "Semantic Score", candidate.get("Best Similarity", 0.0)
            )
            lexical_score = candidate.get("Lexical Score", 0.0)

            rule_boost, matched_intents = calculate_intent_rule_boost(
                requirement_text=requirement_text,
                title=candidate.get("Title") or "",
                evidence=candidate.get("Best Evidence") or "",
                chunk_type=candidate.get("Best Chunk Type") or "",
            )

            final_score = (
                semantic_score * 0.60
                + lexical_score * 0.20
                + graph_score * 0.10
                + rule_boost
            )

            final_score = min(final_score, 1.0)

            enriched = {
                **candidate,
                "Semantic Score": round(semantic_score, 4),
                "Lexical Score": round(lexical_score, 4),
                "Graph Score": round(graph_score, 4),
                "Rule Boost": round(rule_boost, 4),
                "Matched Intents": matched_intents,
                "Final Score": round(final_score, 4),
                "Graph Context": expansion,
                "Related Scope Items": related_scope_items,
                "Explanation": None,
            }

            if generate_explanations:
                enriched["Explanation"] = (
                    self.explanation_service.explain_recommendation(
                        requirement_text=requirement_text,
                        candidate=enriched,
                        graph_context=expansion,
                        related_scope_items=related_scope_items,
                    )
                )

            enriched_candidates.append(enriched)

        enriched_candidates = sorted(
            enriched_candidates,
            key=lambda x: x["Final Score"],
            reverse=True,
        )

        enriched_candidates = enriched_candidates[:top_scope_items]

        return {
            "requirement_text": requirement_text,
            "chunk_matches": chunk_rows,
            "candidates": enriched_candidates,
        }
