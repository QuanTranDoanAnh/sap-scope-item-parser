from collections import defaultdict

from services.embedding_service import EmbeddingService
from repositories.vector_repository import VectorRepository


class SemanticMatchingService:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_repo = VectorRepository()

    def search(self, requirement_text: str, match_count: int = 20) -> list[dict]:
        query_embedding = self.embedding_service.embed_text(requirement_text)

        rows = self.vector_repo.semantic_search(
            query_embedding=query_embedding,
            match_count=match_count,
        )

        return rows

    def aggregate_by_scope_item(self, rows: list[dict]) -> list[dict]:
        grouped = defaultdict(list)

        for row in rows:
            grouped[row["scope_item_code"]].append(row)

        results = []

        for scope_item_code, matches in grouped.items():
            best = max(matches, key=lambda x: x["similarity"])
            avg_top_3 = sum(x["similarity"] for x in matches[:3]) / min(len(matches), 3)

            results.append(
                {
                    "Scope Item ID": scope_item_code,
                    "Title": best.get("title"),
                    "Country": best.get("country"),
                    "Release": best.get("release_version"),
                    "Best Similarity": round(best["similarity"], 4),
                    "Average Top Matches": round(avg_top_3, 4),
                    "Matched Chunks": len(matches),
                    "Best Chunk Type": best.get("chunk_type"),
                    "Best Evidence": best.get("chunk_text", "")[:500],
                    "Source File": best.get("source_file_name"),
                    "Document Type": best.get("document_type"),
                }
            )

        return sorted(
            results,
            key=lambda x: x["Best Similarity"],
            reverse=True,
        )
