from pydantic import BaseModel, Field
from models.document import ParsedDocument


class ScopeItem(BaseModel):
    scope_item_id: str
    title: str | None = None
    release_version: str | None = None
    country: str | None = None
    language: str | None = None

    documents: list[ParsedDocument] = Field(default_factory=list)

    purpose: str | None = None
    roles: list[str] = Field(default_factory=list)
    master_data: list[str] = Field(default_factory=list)
    process_steps: list[str] = Field(default_factory=list)
    apps: list[str] = Field(default_factory=list)
    setup_activities: list[str] = Field(default_factory=list)

    dependencies: list[str] = Field(default_factory=list)
    integration_signals: list[str] = Field(default_factory=list)
    accounting_impact: bool = False

    confidence: str = "LOW"
