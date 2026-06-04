from models.scope_item import ScopeItem
from services.chunking_service import build_chunks_for_scope_items
from services.embedding_service import EmbeddingService
from repositories.vector_repository import VectorRepository


class VectorIndexingService:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_repo = VectorRepository()

    def index_scope_items(self, scope_items: list[ScopeItem]) -> dict:
        chunks = build_chunks_for_scope_items(scope_items)

        if not chunks:
            return {
                "chunk_count": 0,
                "indexed_count": 0,
                "message": "No chunks generated.",
            }

        texts = [chunk.chunk_text for chunk in chunks]
        embeddings = self.embedding_service.embed_texts(texts)

        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        scope_item_codes = sorted({chunk.scope_item_code for chunk in chunks})
        self.vector_repo.delete_chunks_for_scope_items(scope_item_codes)
        self.vector_repo.insert_chunks(chunks)

        return {
            "chunk_count": len(chunks),
            "indexed_count": len(chunks),
            "scope_item_count": len(scope_item_codes),
            "message": "Vector index completed.",
        }
