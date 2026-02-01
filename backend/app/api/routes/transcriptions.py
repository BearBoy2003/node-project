from fastapi import APIRouter, File, HTTPException, UploadFile, status

from backend.app.config import get_settings
from backend.app.schemas.transcriptions import VoiceNoteTranscriptionResponse
from backend.app.services.deepgram import transcribe_audio

router = APIRouter(tags=["transcriptions"])


@router.post(
    "/transcriptions/voice-note",
    response_model=VoiceNoteTranscriptionResponse,
)
async def transcribe_voice_note(
    file: UploadFile = File(...),
) -> VoiceNoteTranscriptionResponse:
    if not file.content_type or not file.content_type.startswith("audio/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Expected an audio file.",
        )

    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded audio file is empty.",
        )

    settings = get_settings()
    try:
        transcript = await transcribe_audio(audio_bytes, content_type=file.content_type)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Voice transcription is temporarily unavailable.",
        ) from error

    return VoiceNoteTranscriptionResponse(
        transcript_text=transcript,
        source="deepgram",
        model=settings.deepgram_model,
    )
