from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import current_user_date, current_user_week_range, get_user_by_telegram_id
from backend.app.db import get_db_session
from backend.app.models.daily_checkin import DailyCheckin
from backend.app.models.user import User
from backend.app.schemas.reminders import (
    DueCheckinReminderUser,
    DueWeeklySummaryUser,
    MarkReminderSentResponse,
    MarkWeeklySummarySentResponse,
    ReminderSettingsResponse,
    ReminderSettingsUpdate,
)

router = APIRouter(tags=["reminders"])


def _user_now(user: User) -> datetime:
    timezone_name = user.timezone or "Europe/Moscow"
    try:
        zone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("Europe/Moscow")
    return datetime.now(timezone.utc).astimezone(zone)


@router.get("/users/{telegram_id}/reminders", response_model=ReminderSettingsResponse)
async def get_reminder_settings(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> ReminderSettingsResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    return ReminderSettingsResponse(
        reminders_enabled=user.reminders_enabled,
        checkin_reminder_hour=user.checkin_reminder_hour,
        weekly_summary_enabled=user.weekly_summary_enabled,
        weekly_summary_hour=user.weekly_summary_hour,
        weekly_summary_weekday=user.weekly_summary_weekday,
    )


@router.put("/users/{telegram_id}/reminders", response_model=ReminderSettingsResponse)
async def update_reminder_settings(
    telegram_id: int,
    payload: ReminderSettingsUpdate,
    session: AsyncSession = Depends(get_db_session),
) -> ReminderSettingsResponse:
    user = await get_user_by_telegram_id(telegram_id, session)

    if payload.reminders_enabled is not None:
        user.reminders_enabled = payload.reminders_enabled
    if payload.checkin_reminder_hour is not None:
        user.checkin_reminder_hour = payload.checkin_reminder_hour
    if payload.weekly_summary_enabled is not None:
        user.weekly_summary_enabled = payload.weekly_summary_enabled
    if payload.weekly_summary_hour is not None:
        user.weekly_summary_hour = payload.weekly_summary_hour
    if payload.weekly_summary_weekday is not None:
        user.weekly_summary_weekday = payload.weekly_summary_weekday

    await session.commit()
    await session.refresh(user)
    return ReminderSettingsResponse(
        reminders_enabled=user.reminders_enabled,
        checkin_reminder_hour=user.checkin_reminder_hour,
        weekly_summary_enabled=user.weekly_summary_enabled,
        weekly_summary_hour=user.weekly_summary_hour,
        weekly_summary_weekday=user.weekly_summary_weekday,
    )


@router.get("/internal/reminders/checkin-due", response_model=list[DueCheckinReminderUser])
async def get_due_checkin_reminders(
    session: AsyncSession = Depends(get_db_session),
) -> list[DueCheckinReminderUser]:
    result = await session.execute(
        select(User).where(User.reminders_enabled.is_(True))
    )
    users = result.scalars().all()

    due_users: list[DueCheckinReminderUser] = []
    for user in users:
        user_now = _user_now(user)
        if user_now.hour != user.checkin_reminder_hour:
            continue

        local_date = user_now.date()
        if user.last_checkin_reminder_date == local_date:
            continue

        checkin_result = await session.execute(
            select(DailyCheckin.id).where(
                DailyCheckin.user_id == user.id,
                DailyCheckin.checkin_date == local_date,
            )
        )
        if checkin_result.scalar_one_or_none() is not None:
            continue

        due_users.append(
            DueCheckinReminderUser(
                telegram_id=user.telegram_id,
                timezone=user.timezone,
                first_name=user.first_name,
                checkin_reminder_hour=user.checkin_reminder_hour,
            )
        )

    return due_users


@router.get("/internal/reminders/weekly-summary-due", response_model=list[DueWeeklySummaryUser])
async def get_due_weekly_summaries(
    session: AsyncSession = Depends(get_db_session),
) -> list[DueWeeklySummaryUser]:
    result = await session.execute(
        select(User).where(User.weekly_summary_enabled.is_(True))
    )
    users = result.scalars().all()

    due_users: list[DueWeeklySummaryUser] = []
    for user in users:
        user_now = _user_now(user)
        if user_now.weekday() != user.weekly_summary_weekday:
            continue
        if user_now.hour != user.weekly_summary_hour:
            continue
        week_start, _ = current_user_week_range(user)
        if user.last_weekly_summary_week_start == week_start:
            continue

        due_users.append(
            DueWeeklySummaryUser(
                telegram_id=user.telegram_id,
                timezone=user.timezone,
                first_name=user.first_name,
                weekly_summary_hour=user.weekly_summary_hour,
                weekly_summary_weekday=user.weekly_summary_weekday,
            )
        )

    return due_users


@router.post(
    "/internal/reminders/checkin-sent/{telegram_id}",
    response_model=MarkReminderSentResponse,
)
async def mark_checkin_reminder_sent(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> MarkReminderSentResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    user.last_checkin_reminder_date = current_user_date(user)
    await session.commit()
    return MarkReminderSentResponse()


@router.post(
    "/internal/reminders/weekly-summary-sent/{telegram_id}",
    response_model=MarkWeeklySummarySentResponse,
)
async def mark_weekly_summary_sent(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> MarkWeeklySummarySentResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    week_start, _ = current_user_week_range(user)
    user.last_weekly_summary_week_start = week_start
    await session.commit()
    return MarkWeeklySummarySentResponse()
