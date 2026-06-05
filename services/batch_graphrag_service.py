from collections import defaultdict
from typing import Any

from services.graphrag_service import GraphRAGService
from services.requirement_segmentation_service import RequirementSegment


class BatchGraphRAGService:
    def __init__(self):
        self.graphrag_service = GraphRAGService()

    def close(self) -> None:
        self.graphrag_service.close()

    def match_requirement_segments(
        self,
        segments: list[RequirementSegment],
        semantic_match_count: int = 30,
        top_scope_items_per_segment: int = 10,
        max_final_candidates: int = 120,
        generate_explanations: bool = False,
    ) -> dict[str, Any]:
        all_segment_results = []
        candidate_map = defaultdict(list)

        for segment in segments:
            result = self.graphrag_service.match_requirements(
                requirement_text=segment.text,
                semantic_match_count=semantic_match_count,
                top_scope_items=top_scope_items_per_segment,
                generate_explanations=generate_explanations,
            )

            segment_candidates = result.get("candidates", [])

            all_segment_results.append(
                {
                    "segment_id": segment.segment_id,
                    "segment_title": segment.title,
                    "segment_text": segment.text,
                    "candidates": segment_candidates,
                }
            )

            for candidate in segment_candidates:
                scope_id = candidate.get("Scope Item ID")
                if scope_id:
                    candidate_map[scope_id].append(
                        {
                            "segment_id": segment.segment_id,
                            "segment_title": segment.title,
                            "segment_text": segment.text[:1000],
                            "candidate": candidate,
                        }
                    )

        aggregated_candidates = self.aggregate_candidates(candidate_map)

        aggregated_candidates = sorted(
            aggregated_candidates,
            key=lambda x: x["Final Score"],
            reverse=True,
        )[:max_final_candidates]

        return {
            "segments": [
                {
                    "segment_id": s.segment_id,
                    "title": s.title,
                    "text": s.text,
                }
                for s in segments
            ],
            "segment_results": all_segment_results,
            "candidates": aggregated_candidates,
        }

    def aggregate_candidates(self, candidate_map: dict) -> list[dict]:
        aggregated = []

        for scope_id, matches in candidate_map.items():
            candidates = [m["candidate"] for m in matches]

            best = max(candidates, key=lambda x: x.get("Final Score", 0))
            avg_score = sum(c.get("Final Score", 0) for c in candidates) / len(
                candidates
            )
            max_score = max(c.get("Final Score", 0) for c in candidates)

            supporting_segments = [
                {
                    "segment_id": m["segment_id"],
                    "segment_title": m["segment_title"],
                    "segment_text": m["segment_text"],
                    "score": m["candidate"].get("Final Score"),
                    "evidence": m["candidate"].get("Best Evidence"),
                }
                for m in matches
            ]

            # Frequency matters for long RFPs.
            frequency_boost = min(len(matches) * 0.03, 0.15)

            aggregated_score = min(
                max_score * 0.65 + avg_score * 0.25 + frequency_boost,
                1.0,
            )

            merged = {
                **best,
                "Final Score": round(aggregated_score, 4),
                "Best Segment Score": round(max_score, 4),
                "Average Segment Score": round(avg_score, 4),
                "Matched Segment Count": len(matches),
                "Supporting Segments": supporting_segments,
            }

            aggregated.append(merged)

        return aggregated
