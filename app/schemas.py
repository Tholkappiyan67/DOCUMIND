from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    document_ids: list[str] = Field(min_length=1, max_length=5)
    question: str = Field(min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict]


class SummarizeRequest(BaseModel):
    document_id: str
    style: Literal["summary", "key_points", "keywords"] = "summary"


class CompareRequest(BaseModel):
    document_id: str
    other_id: str
