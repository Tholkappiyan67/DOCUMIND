from pydantic import BaseModel, Field
from typing import Literal


class SummarizeRequest(BaseModel):
    document_id: str
    style: Literal["summary", "key_points", "keywords"] = "summary"


class CompareRequest(BaseModel):
    document_id: str
    other_id: str


class ChatRequest(BaseModel):
    document_id: str
    question: str = Field(min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    answer: str
    sources: list[dict]