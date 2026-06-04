from pydantic import BaseModel, Field


class ScopeItemChunk(BaseModel):
    scope_item_code: str
    title: str | None = None
    country: str = ""
    release_version: str = ""

    chunk_type: str
    chunk_text: str
    chunk_index: int = 0

    source_file_name: str | None = None
    document_type: str | None = None

    metadata: dict = Field(default_factory=dict)
    embedding: list[float] | None = None
