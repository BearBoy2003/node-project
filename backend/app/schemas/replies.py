from typing import Literal

from pydantic import BaseModel


class SupportiveReplyResponse(BaseModel):
    reply_text: str
    source: Literal["llm", "fallback"]
