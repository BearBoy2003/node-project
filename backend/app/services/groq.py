import httpx

from backend.app.config import get_settings


def _extract_text(data: dict) -> str:
    choices = data.get("choices") or []
    if not choices:
        return ""

    message = choices[0].get("message") or {}
    content = message.get("content", "")
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        parts = [
            part.get("text", "").strip()
            for part in content
            if isinstance(part, dict)
        ]
        return " ".join(part for part in parts if part).strip()

    return ""


def normalize_generated_text(text: str, *, limit: int) -> str:
    cleaned = " ".join(text.split()).strip()
    if not cleaned:
        return ""
    return cleaned[:limit].strip()


async def generate_text(
    prompt: str,
    *,
    system_prompt: str | None = None,
    temperature: float = 0.4,
    max_tokens: int | None = None,
) -> str:
    settings = get_settings()
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured")

    messages: list[dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload: dict[str, object] = {
        "model": settings.groq_model,
        "messages": messages,
        "temperature": temperature,
    }
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens

    async with httpx.AsyncClient(
        base_url=settings.groq_base_url,
        timeout=settings.groq_timeout,
        headers={
            "Authorization": f"Bearer {settings.groq_api_key}",
            "Content-Type": "application/json",
        },
    ) as client:
        response = await client.post(
            "/chat/completions",
            json=payload,
        )
        response.raise_for_status()
        return _extract_text(response.json())
