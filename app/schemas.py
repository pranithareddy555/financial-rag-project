from pydantic import BaseModel, Field
from typing import List, Optional


class HealthResponse(BaseModel):
    status: str
    collection_name: str
    use_ollama: bool
    ollama_model: str


class IngestResponse(BaseModel):
    files_processed: int
    chunks_created: int
    collection_name: str
    files: List[str]


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    top_k: Optional[int] = Field(default=None, ge=1, le=10)


class Citation(BaseModel):
    source_file: Optional[str] = None
    page_numbers: List[int] = []
    chunk_id: Optional[str] = None
    preview: Optional[str] = None


class AskResponse(BaseModel):
    answer: str
    citations: List[Citation]
    method: str
