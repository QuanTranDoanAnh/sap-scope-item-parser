from enum import Enum
from pathlib import Path
from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    TEST_SCRIPT = "TEST_SCRIPT"
    SETUP_INSTRUCTION = "SETUP_INSTRUCTION"
    UNKNOWN = "UNKNOWN"


class ParsedDocument(BaseModel):
    file_name: str
    file_path: str
    file_extension: str

    scope_item_id: str | None = None
    release_version: str | None = None
    language: str | None = None
    country: str | None = None
    source_bytes: bytes | None = Field(default=None, exclude=True)

    document_type: DocumentType = DocumentType.UNKNOWN

    raw_text: str = ""
    text_length: int = 0
    extraction_status: str = "PENDING"
    extraction_error: str | None = None

    @classmethod
    def from_path(cls, path: Path) -> "ParsedDocument":
        return cls(
            file_name=path.name,
            file_path=str(path),
            file_extension=path.suffix.lower(),
            source_bytes=path.read_bytes() if path.is_file() else None,
        )
