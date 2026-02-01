from typing import Literal

from pydantic import BaseModel


class VoiceNoteTranscriptionResponse(BaseModel):
    transcript_text: str
    source: Literal["deepgram"]
    model: str
