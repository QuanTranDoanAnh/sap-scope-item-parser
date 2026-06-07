from collections import defaultdict
from typing import Any

from services.graphrag_service import GraphRAGService


class RequirementScopeMatchingService:
    def __init__(self):
        self.graphrag_service = GraphRAGService()

    def close(self) -> None:
        self.graphrag_service.close()

    def match_requirements_to_scope_items(
        self,
        requirements: list[dict[str, Any]],
        semantic_match_count: int = 30,
        top_scope_items_per_requirement: int = 10,
        max_final_scope_items: int = 100,
        generate_explanations: bool = False,
        progress_callback=None,
    ) -> dict[str, Any]:
        requirement_level_matches: list[dict[str, Any]] = []
        candidate_map: dict[str, list[dict[str, Any]]] = defaultdict(list)

        total_requirements = len(requirements)

        for index, req in enumerate(requirements, start=1):
            if progress_callback:
                progress_callback(
                    index=index,
                    total=total_requirements,
                    requirement_code=req.get("requirement_code"),
                    requirement_text=req.get("requirement_text"),
                )

            query_text = self._build_requirement_query(req)

            result = self.graphrag_service.match_requirements(
                requirement_text=query_text,
                semantic_match_count=semantic_match_count,
                top_scope_items=top_scope_items_per_requirement,
                generate_explanations=generate_explanations,
            )

            candidates = result.get("candidates", [])

            for candidate in candidates:
                scope_item_code = candidate.get("Scope Item ID")

                if not scope_item_code:
                    continue

                match_row = self._build_requirement_match_row(
                    requirement=req,
                    candidate=candidate,
                )

                requirement_level_matches.append(match_row)
                candidate_map[scope_item_code].append(match_row)

        aggregated_candidates = self._aggregate_scope_item_candidates(candidate_map)

        aggregated_candidates = sorted(
            aggregated_candidates,
            key=lambda x: x.get("Final Score", 0),
            reverse=True,
        )[:max_final_scope_items]

        return {
            "requirement_level_matches": requirement_level_matches,
            "aggregated_candidates": aggregated_candidates,
        }

    def _build_requirement_query(self, req: dict[str, Any]) -> str:
        keywords = req.get("keywords") or []

        if isinstance(keywords, str):
            keywords_text = keywords
        else:
            keywords_text = ", ".join(keywords)

        return "\n".join(
            [
                f"Business area: {req.get('business_area') or ''}",
                f"Process name: {req.get('process_name') or ''}",
                f"Requirement: {req.get('requirement_text') or ''}",
                f"Keywords: {keywords_text}",
            ]
        ).strip()

    def _build_requirement_match_row(
        self,
        requirement: dict[str, Any],
        candidate: dict[str, Any],
    ) -> dict[str, Any]:
        matched_intents = candidate.get("Matched Intents") or []

        if isinstance(matched_intents, list):
            matched_intents_text = ", ".join(matched_intents)
        else:
            matched_intents_text = str(matched_intents)

        return {
            "extracted_requirement_id": requirement.get("id"),
            "requirement_code": requirement.get("requirement_code"),
            "requirement_text": requirement.get("requirement_text"),
            "business_area": requirement.get("business_area"),
            "process_name": requirement.get("process_name"),
            "scope_item_code": candidate.get("Scope Item ID"),
            "title": candidate.get("Title"),
            "country": candidate.get("Country"),
            "release_version": candidate.get("Release"),
            "final_score": candidate.get("Final Score"),
            "semantic_score": candidate.get("Semantic Score"),
            "lexical_score": candidate.get("Lexical Score"),
            "graph_score": candidate.get("Graph Score"),
            "rule_boost": candidate.get("Rule Boost"),
            "recall_source": candidate.get("Recall Source"),
            "matched_intents": matched_intents_text,
            "best_chunk_type": candidate.get("Best Chunk Type"),
            "source_file": candidate.get("Source File"),
            "document_type": candidate.get("Document Type"),
            "best_evidence": candidate.get("Best Evidence"),
            "graph_context": candidate.get("Graph Context") or {},
            "related_scope_items": candidate.get("Related Scope Items") or [],
        }

    def _aggregate_scope_item_candidates(
        self,
        candidate_map: dict[str, list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        aggregated: list[dict[str, Any]] = []

        for scope_item_code, matches in candidate_map.items():
            best_match = max(matches, key=lambda x: float(x.get("final_score") or 0))

            scores = [float(m.get("final_score") or 0) for m in matches]
            semantic_scores = [float(m.get("semantic_score") or 0) for m in matches]
            lexical_scores = [float(m.get("lexical_score") or 0) for m in matches]
            graph_scores = [float(m.get("graph_score") or 0) for m in matches]
            rule_boosts = [float(m.get("rule_boost") or 0) for m in matches]

            best_score = max(scores)
            avg_score = sum(scores) / len(scores)

            matched_requirement_count = len(matches)
            frequency_boost = min(matched_requirement_count * 0.03, 0.15)

            final_score = min(
                best_score * 0.60 + avg_score * 0.25 + frequency_boost,
                1.0,
            )

            supporting_segments = [
                {
                    "requirement_code": m.get("requirement_code"),
                    "business_area": m.get("business_area"),
                    "process_name": m.get("process_name"),
                    "requirement_text": m.get("requirement_text"),
                    "score": m.get("final_score"),
                    "evidence": m.get("best_evidence"),
                }
                for m in matches
            ]

            matched_intents = sorted(
                {
                    intent.strip()
                    for m in matches
                    for intent in str(m.get("matched_intents") or "").split(",")
                    if intent.strip()
                }
            )

            aggregated.append(
                {
                    "Scope Item ID": scope_item_code,
                    "Title": best_match.get("title"),
                    "Country": best_match.get("country"),
                    "Release": best_match.get("release_version"),
                    "Final Score": round(final_score, 4),
                    "Semantic Score": round(max(semantic_scores), 4),
                    "Lexical Score": round(max(lexical_scores), 4),
                    "Graph Score": round(max(graph_scores), 4),
                    "Rule Boost": round(max(rule_boosts), 4),
                    "Recall Source": best_match.get("recall_source"),
                    "Matched Intents": matched_intents,
                    "Best Chunk Type": best_match.get("best_chunk_type"),
                    "Source File": best_match.get("source_file"),
                    "Document Type": best_match.get("document_type"),
                    "Best Evidence": best_match.get("best_evidence"),
                    "Graph Context": best_match.get("graph_context") or {},
                    "Related Scope Items": best_match.get("related_scope_items") or [],
                    "Matched Requirement Count": matched_requirement_count,
                    "Best Requirement Score": round(best_score, 4),
                    "Average Requirement Score": round(avg_score, 4),
                    "Supporting Segments": supporting_segments,
                }
            )

        return aggregated
