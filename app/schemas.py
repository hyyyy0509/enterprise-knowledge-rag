from datetime import datetime

from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    chunk_count: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class QuestionRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    session_id: str = Field(default="default", min_length=1, max_length=64)


class SourceItem(BaseModel):
    filename: str
    chunk_index: int
    content: str


class AnswerResponse(BaseModel):
    answer: str
    sources: list[SourceItem]


class HealthResponse(BaseModel):
    status: str
    app: str
    model_configured: bool

