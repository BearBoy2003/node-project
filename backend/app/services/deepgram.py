import httpx

from backend.app.config import get_settings


def _extract_transcript(data: dict) -> str:
    results = data.get("results") or {}
    channels = results.get("channels") or []
    if not channels:
        return ""

    alternatives = channels[0].get("alternatives") or []
    if not alternatives:
        return ""

    return str(alternatives[0].get("transcript", "")).strip()


def normalize_transcript(text: str, limit: int = 500) -> str:
    cleaned = " ".join(text.split()).strip()
    if not cleaned:
        return ""
    return cleaned[:limit].strip()


async def transcribe_audio(
    audio_bytes: bytes,
    *,
    content_type: str,
) -> str:
    settings = get_settings()
    if not settings.deepgram_api_key:
        raise RuntimeError("DEEPGRAM_API_KEY is not configured")

    async with httpx.AsyncClient(
        base_url=settings.deepgram_base_url,
        timeout=settings.deepgram_timeout,
        headers={
            "Authorization": f"Token {settings.deepgram_api_key}",
            "Content-Type": content_type or "application/octet-stream",
        },
    ) as client:
        response = await client.post(
            "/listen",
            params={
                "model": settings.deepgram_model,
                "language": settings.deepgram_language,
                "smart_format": "true",
                "punctuate": "true",
            },
            content=audio_bytes,
        )
        response.raise_for_status()
        transcript = normalize_transcript(_extract_transcript(response.json()))
        if not transcript:
            raise ValueError("No speech detected in the audio")
        return transcript
