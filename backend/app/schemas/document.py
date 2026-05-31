from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class DocumentResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    storage_path: str
    created_at: datetime


class QueryRequest(BaseModel):
    project_id: str
    question: str


class Citation(BaseModel):
    source: str
    source_type: str  # "github" | "jira" | "slack" | "document"
    source_url: Optional[str] = None
    excerpt: Optional[str] = None


class QueryResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation] = []
    confidence: float = 0.0
    project_id: str


class QueryHistoryResponse(BaseModel):
    id: str
    project_id: str
    question: str
    answer: str
    citations: list[Citation] = []
    confidence: float = 0.0
    created_at: datetime
