from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import current_user_date, get_user_by_telegram_id
from backend.app.db import get_db_session
from backend.app.models.habit import Habit
from backend.app.models.habit_log import HabitLog
from backend.app.schemas.habit_logs import TodayHabitItem, TodayHabitListResponse, TodayHabitUpdateRequest

router = APIRouter(tags=["habit-logs"])


@router.get("/users/{telegram_id}/habits/today", response_model=TodayHabitListResponse)
async def get_today_habits(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> TodayHabitListResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    today = current_user_date(user)

    habit_result = await session.execute(
        select(Habit).where(Habit.user_id == user.id, Habit.is_active.is_(True)).order_by(Habit.title)
    )
    habits = habit_result.scalars().all()
    if not habits:
        return TodayHabitListResponse(log_date=today, items=[])

    habit_ids = [habit.id for habit in habits]
    log_result = await session.execute(
        select(HabitLog).where(HabitLog.habit_id.in_(habit_ids), HabitLog.log_date == today)
    )
    logs_by_habit_id = {log.habit_id: log for log in log_result.scalars().all()}

    return TodayHabitListResponse(
        log_date=today,
        items=[
            TodayHabitItem(
                id=habit.id,
                title=habit.title,
                done=logs_by_habit_id.get(habit.id).done if habit.id in logs_by_habit_id else False,
            )
            for habit in habits
        ],
    )


@router.put("/users/{telegram_id}/habits/today", response_model=TodayHabitListResponse)
async def replace_today_habits(
    telegram_id: int,
    payload: TodayHabitUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TodayHabitListResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    today = current_user_date(user)

    habit_result = await session.execute(
        select(Habit).where(Habit.user_id == user.id, Habit.is_active.is_(True)).order_by(Habit.title)
    )
    habits = habit_result.scalars().all()
    if not habits:
        return TodayHabitListResponse(log_date=today, items=[])

    habit_ids = {habit.id for habit in habits}
    selected_ids = {habit_id for habit_id in payload.completed_habit_ids if habit_id in habit_ids}

    log_result = await session.execute(
        select(HabitLog).where(HabitLog.habit_id.in_(habit_ids), HabitLog.log_date == today)
    )
    existing_logs = {log.habit_id: log for log in log_result.scalars().all()}

    for habit in habits:
        done = habit.id in selected_ids
        log = existing_logs.get(habit.id)
        if log is None:
            session.add(HabitLog(habit_id=habit.id, log_date=today, done=done))
            continue

        log.done = done
        log.updated_at = datetime.now(timezone.utc)

    await session.commit()
    return await get_today_habits(telegram_id, session)
