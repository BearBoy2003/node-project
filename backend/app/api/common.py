from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import get_settings
from backend.app.models.user import User
from shared.constants import BACKEND_AUTH_HEADER


async def get_user_by_telegram_id(telegram_id: int, session: AsyncSession) -> User:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found. Call /users/upsert first.",
        )
    return user


def current_user_date(user: User) -> date:
    timezone_name = user.timezone or "Europe/Moscow"
    try:
        zone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("Europe/Moscow")
    return datetime.now(zone).date()


def current_user_week_range(user: User) -> tuple[date, date]:
    today = current_user_date(user)
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


def verify_backend_request(request: Request) -> None:
    settings = get_settings()
    if not settings.backend_api_secret:
        return

    provided_secret = request.headers.get(BACKEND_AUTH_HEADER, "")
    if provided_secret != settings.backend_api_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid backend request secret.",
        )
