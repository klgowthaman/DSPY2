from pydantic import BaseModel
from typing import Optional


class LLMConfigCreate(BaseModel):
    provider: str  # "openai" | "anthropic" | "ollama" | "groq"
    api_key: Optional[str] = None
    model: str
    base_url: Optional[str] = None  # for Ollama / custom endpoints


class LLMConfigResponse(BaseModel):
    project_id: str
    provider: Optional[str] = None
    model: Optional[str] = None
    base_url: Optional[str] = None
    configured: bool = False
    # api_key intentionally omitted
