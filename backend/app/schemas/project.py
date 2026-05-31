from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ProjectCreate(BaseModel):
    project_name: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    status: Optional[str] = None


class ProjectResponse(BaseModel):
    id: str
    user_id: str
    project_name: str
    description: Optional[str] = None
    status: str = "active"
    created_at: datetime
    last_indexed: Optional[datetime] = None
