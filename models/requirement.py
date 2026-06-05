from pydantic import BaseModel, Field


class ExtractedRequirement(BaseModel):
    requirement_code: str
    business_area: str | None = None
    process_name: str | None = None
    requirement_text: str

    keywords: list[str] = Field(default_factory=list)
    priority: str = "MEDIUM"
    source_excerpt: str | None = None

    extraction_method: str = "DETERMINISTIC"
    confidence: float = 0.0
