from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import current_user_date, get_user_by_telegram_id
from backend.app.db import get_db_session
from backend.app.models.daily_checkin import DailyCheckin
from backend.app.schemas.checkins import (
    DailyCheckinResponse,
    DailyCheckinUpsertRequest,
    DailyCheckinUpsertResponse,
)

router = APIRouter(tags=["checkins"])


@router.get("/users/{telegram_id}/checkin/today", response_model=DailyCheckinResponse)
async def get_today_checkin(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> DailyCheckin:
    user = await get_user_by_telegram_id(telegram_id, session)
    today = current_user_date(user)
    result = await session.execute(
        select(DailyCheckin).where(
            DailyCheckin.user_id == user.id,
            DailyCheckin.checkin_date == today,
        )
    )
    checkin = result.scalar_one_or_none()
    if checkin is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No check-in for today.",
        )
    return checkin


@router.put("/users/{telegram_id}/checkin/today", response_model=DailyCheckinUpsertResponse)
async def upsert_today_checkin(
    telegram_id: int,
    payload: DailyCheckinUpsertRequest,
    session: AsyncSession = Depends(get_db_session),
) -> DailyCheckinUpsertResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    today = current_user_date(user)
    result = await session.execute(
        select(DailyCheckin).where(
            DailyCheckin.user_id == user.id,
            DailyCheckin.checkin_date == today,
        )
    )
    checkin = result.scalar_one_or_none()
    created = checkin is None

    normalized_note = payload.note.strip() if payload.note else None
    if normalized_note == "":
        normalized_note = None

    if checkin is None:
        checkin = DailyCheckin(
            user_id=user.id,
            checkin_date=today,
            mood_score=payload.mood_score,
            energy_score=payload.energy_score,
            note=normalized_note,
        )
        session.add(checkin)
    else:
        checkin.mood_score = payload.mood_score
        checkin.energy_score = payload.energy_score
        checkin.note = normalized_note
        checkin.updated_at = datetime.now(timezone.utc)

    await session.commit()
    await session.refresh(checkin)

    return DailyCheckinUpsertResponse(
        id=checkin.id,
        checkin_date=checkin.checkin_date,
        mood_score=checkin.mood_score,
        energy_score=checkin.energy_score,
        note=checkin.note,
        created_at=checkin.created_at,
        updated_at=checkin.updated_at,
        created=created,
    )
