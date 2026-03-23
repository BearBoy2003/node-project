import logging
from typing import Any

import httpx
from aiogram.types import User as TelegramUser

from bot.app.config import get_settings
from shared.constants import BACKEND_AUTH_HEADER

logger = logging.getLogger(__name__)


async def _request(method: str, path: str, **kwargs) -> httpx.Response:
    settings = get_settings()
    headers = dict(kwargs.pop("headers", {}) or {})
    if settings.backend_api_secret:
        headers[BACKEND_AUTH_HEADER] = settings.backend_api_secret

    async with httpx.AsyncClient(
        base_url=settings.backend_base_url,
        timeout=kwargs.pop("timeout", settings.backend_request_timeout),
    ) as client:
        response = await client.request(method, path, headers=headers, **kwargs)
        response.raise_for_status()
        return response


async def upsert_telegram_user(user: TelegramUser) -> bool:
    payload = {
        "telegram_id": user.id,
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "language_code": user.language_code,
        "timezone": "Europe/Moscow",
    }

    try:
        await _request("POST", "/api/v1/users/upsert", json=payload)
    except httpx.HTTPError as error:
        logger.warning("Could not upsert telegram user %s: %s", user.id, error)
        return False

    return True


async def get_user_habits(telegram_id: int) -> list[str]:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/habits")
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return []
        logger.warning("Could not fetch habits for user %s: %s", telegram_id, error)
        return []
    except httpx.HTTPError as error:
        logger.warning("Could not fetch habits for user %s: %s", telegram_id, error)
        return []

    data = response.json()
    return [item["title"] for item in data.get("items", [])]


async def replace_user_habits(telegram_id: int, habits: list[str]) -> bool:
    try:
        await _request("PUT", f"/api/v1/users/{telegram_id}/habits", json={"habits": habits})
    except httpx.HTTPError as error:
        logger.warning("Could not save habits for user %s: %s", telegram_id, error)
        return False

    return True


async def get_today_habits(telegram_id: int) -> dict | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/habits/today")
    except httpx.HTTPError as error:
        logger.warning("Could not fetch today's habits for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def update_today_habits(telegram_id: int, completed_habit_ids: list[int]) -> dict | None:
    try:
        response = await _request(
            "PUT",
            f"/api/v1/users/{telegram_id}/habits/today",
            json={"completed_habit_ids": completed_habit_ids},
        )
    except httpx.HTTPError as error:
        logger.warning("Could not update today's habits for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def get_today_checkin(telegram_id: int) -> dict | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/checkin/today")
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return None
        logger.warning("Could not fetch today's check-in for user %s: %s", telegram_id, error)
        return None
    except httpx.HTTPError as error:
        logger.warning("Could not fetch today's check-in for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def upsert_today_checkin(
    telegram_id: int,
    mood_score: int,
    energy_score: int,
    note: str | None,
) -> dict | None:
    payload = {
        "mood_score": mood_score,
        "energy_score": energy_score,
        "note": note,
    }

    try:
        response = await _request("PUT", f"/api/v1/users/{telegram_id}/checkin/today", json=payload)
    except httpx.HTTPError as error:
        logger.warning("Could not save today's check-in for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def send_assistant_message(
    telegram_id: int,
    *,
    text: str,
    content_type: str = "text",
) -> dict | None:
    try:
        response = await _request(
            "POST",
            f"/api/v1/users/{telegram_id}/assistant/messages",
            json={
                "text": text,
                "content_type": content_type,
            },
        )
    except httpx.HTTPError as error:
        logger.warning("Could not process assistant message for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def get_assistant_profile(telegram_id: int) -> dict | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/assistant/profile")
    except httpx.HTTPError as error:
        logger.warning("Could not fetch assistant profile for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def update_assistant_profile(
    telegram_id: int,
    *,
    preferred_name: str | None = None,
    age: int | None = None,
    city: str | None = None,
    occupation: str | None = None,
) -> dict | None:
    payload = {
        "preferred_name": preferred_name,
        "age": age,
        "city": city,
        "occupation": occupation,
    }
    try:
        response = await _request("PUT", f"/api/v1/users/{telegram_id}/assistant/profile", json=payload)
    except httpx.HTTPError as error:
        logger.warning("Could not update assistant profile for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def get_weekly_summary(telegram_id: int) -> dict | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/summary/week")
    except httpx.HTTPError as error:
        logger.warning("Could not fetch weekly summary for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def get_weekly_summary_chart(telegram_id: int) -> bytes | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/summary/week/chart")
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return None
        logger.warning("Could not fetch weekly summary chart for user %s: %s", telegram_id, error)
        return None
    except httpx.HTTPError as error:
        logger.warning("Could not fetch weekly summary chart for user %s: %s", telegram_id, error)
        return None

    return response.content


async def get_weekly_state_chart(telegram_id: int) -> bytes | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/summary/week/chart/state")
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return None
        logger.warning("Could not fetch weekly state chart for user %s: %s", telegram_id, error)
        return None
    except httpx.HTTPError as error:
        logger.warning("Could not fetch weekly state chart for user %s: %s", telegram_id, error)
        return None

    return response.content


async def get_weekly_habits_chart(telegram_id: int) -> bytes | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/summary/week/chart/habits")
    except httpx.HTTPStatusError as error:
        if error.response.status_code == 404:
            return None
        logger.warning("Could not fetch weekly habits chart for user %s: %s", telegram_id, error)
        return None
    except httpx.HTTPError as error:
        logger.warning("Could not fetch weekly habits chart for user %s: %s", telegram_id, error)
        return None

    return response.content


async def get_reminder_settings(telegram_id: int) -> dict | None:
    try:
        response = await _request("GET", f"/api/v1/users/{telegram_id}/reminders")
    except httpx.HTTPError as error:
        logger.warning("Could not fetch reminder settings for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def update_reminder_settings(
    telegram_id: int,
    *,
    reminders_enabled: bool | None = None,
    checkin_reminder_hour: int | None = None,
    weekly_summary_enabled: bool | None = None,
    weekly_summary_hour: int | None = None,
    weekly_summary_weekday: int | None = None,
) -> dict | None:
    payload = {
        "reminders_enabled": reminders_enabled,
        "checkin_reminder_hour": checkin_reminder_hour,
        "weekly_summary_enabled": weekly_summary_enabled,
        "weekly_summary_hour": weekly_summary_hour,
        "weekly_summary_weekday": weekly_summary_weekday,
    }
    try:
        response = await _request("PUT", f"/api/v1/users/{telegram_id}/reminders", json=payload)
    except httpx.HTTPError as error:
        logger.warning("Could not update reminder settings for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def get_due_checkin_reminders() -> list[dict[str, Any]]:
    try:
        response = await _request("GET", "/api/v1/internal/reminders/checkin-due")
    except httpx.HTTPError as error:
        logger.warning("Could not fetch due check-in reminders: %s", error)
        return []

    return response.json()


async def get_due_weekly_summaries() -> list[dict[str, Any]]:
    try:
        response = await _request("GET", "/api/v1/internal/reminders/weekly-summary-due")
    except httpx.HTTPError as error:
        logger.warning("Could not fetch due weekly summaries: %s", error)
        return []

    return response.json()


async def mark_checkin_reminder_sent(telegram_id: int) -> bool:
    try:
        await _request("POST", f"/api/v1/internal/reminders/checkin-sent/{telegram_id}")
    except httpx.HTTPError as error:
        logger.warning("Could not mark check-in reminder as sent for user %s: %s", telegram_id, error)
        return False

    return True


async def mark_weekly_summary_sent(telegram_id: int) -> bool:
    try:
        await _request("POST", f"/api/v1/internal/reminders/weekly-summary-sent/{telegram_id}")
    except httpx.HTTPError as error:
        logger.warning("Could not mark weekly summary as sent for user %s: %s", telegram_id, error)
        return False

    return True


async def generate_today_supportive_reply(telegram_id: int) -> dict | None:
    try:
        response = await _request("POST", f"/api/v1/users/{telegram_id}/checkin/today/reply")
    except httpx.HTTPError as error:
        logger.warning("Could not generate supportive reply for user %s: %s", telegram_id, error)
        return None

    return response.json()


async def transcribe_voice_note(
    audio_bytes: bytes,
    *,
    filename: str,
    content_type: str,
) -> dict[str, Any] | None:
    settings = get_settings()
    try:
        response = await _request(
            "POST",
            "/api/v1/transcriptions/voice-note",
            timeout=settings.transcription_request_timeout,
            files={
                "file": (filename, audio_bytes, content_type),
            },
        )
    except httpx.HTTPError as error:
        logger.warning("Could not transcribe voice note: %s", error)
        return None

    return response.json()
