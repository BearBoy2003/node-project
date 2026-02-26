from typing import Literal

from pydantic import BaseModel, Field


AssistantContentType = Literal["text", "voice_transcript"]


class AssistantMessageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    content_type: AssistantContentType = "text"


class AssistantMessageResponse(BaseModel):
    reply_text: str
    source: Literal["llm", "fallback"]


class AssistantProfileResponse(BaseModel):
    preferred_name: str | None = None
    age: int | None = None
    city: str | None = None
    occupation: str | None = None


class AssistantProfileUpdateRequest(BaseModel):
    preferred_name: str | None = Field(default=None, max_length=255)
    age: int | None = Field(default=None, ge=1, le=120)
    city: str | None = Field(default=None, max_length=255)
    occupation: str | None = Field(default=None, max_length=255)
