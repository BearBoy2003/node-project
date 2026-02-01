from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import current_user_date, get_user_by_telegram_id
from backend.app.db import get_db_session
from backend.app.models.daily_checkin import DailyCheckin
from backend.app.models.habit import Habit
from backend.app.schemas.replies import SupportiveReplyResponse
from backend.app.services.supportive_reply import generate_supportive_reply

router = APIRouter(tags=["replies"])


@router.post("/users/{telegram_id}/checkin/today/reply", response_model=SupportiveReplyResponse)
async def generate_today_reply(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> SupportiveReplyResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    today = current_user_date(user)

    checkin_result = await session.execute(
        select(DailyCheckin).where(
            DailyCheckin.user_id == user.id,
            DailyCheckin.checkin_date == today,
        )
    )
    checkin = checkin_result.scalar_one_or_none()
    if checkin is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No check-in for today.",
        )

    habits_result = await session.execute(
        select(Habit).where(Habit.user_id == user.id, Habit.is_active.is_(True)).order_by(Habit.title)
    )
    habits = habits_result.scalars().all()

    reply_text, source = await generate_supportive_reply(checkin, habits)
    return SupportiveReplyResponse(reply_text=reply_text, source=source)
