from typing import Literal

from pydantic import BaseModel, Field


AssistantContentType = Literal["text"]


class AssistantMessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    content_type: AssistantContentType = "text"


class AssistantMessageResponse(BaseModel):
    reply_text: str
    source: Literal["llm", "fallback"]
