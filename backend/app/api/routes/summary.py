from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.app.api.common import current_user_date, current_user_week_range, get_user_by_telegram_id
from backend.app.db import get_db_session
from backend.app.models.daily_checkin import DailyCheckin
from backend.app.models.habit import Habit
from backend.app.schemas.habit_logs import WeeklyHabitProgress, WeeklySummaryResponse
from backend.app.services.weekly_chart import (
    build_weekly_habits_chart,
    build_weekly_state_chart,
    build_weekly_summary_chart,
)
from backend.app.services.weekly_summary import generate_weekly_summary

router = APIRouter(tags=["summary"])


def _has_habit_log_for_date(habit: Habit, target_date) -> bool:
    return any(log.log_date == target_date for log in habit.logs)


async def _collect_weekly_summary_data(
    telegram_id: int,
    session: AsyncSession,
) -> tuple[dict, list[DailyCheckin], list[WeeklyHabitProgress]]:
    user = await get_user_by_telegram_id(telegram_id, session)
    week_start, week_end = current_user_week_range(user)
    today = current_user_date(user)

    checkin_result = await session.execute(
        select(DailyCheckin).where(
            DailyCheckin.user_id == user.id,
            DailyCheckin.checkin_date >= week_start,
            DailyCheckin.checkin_date <= week_end,
        ).order_by(DailyCheckin.checkin_date)
    )
    checkins = checkin_result.scalars().all()

    habit_result = await session.execute(
        select(Habit)
        .where(Habit.user_id == user.id, Habit.is_active.is_(True))
        .options(selectinload(Habit.logs))
        .order_by(Habit.title)
    )
    habits = habit_result.scalars().all()

    has_today_checkin = any(checkin.checkin_date == today for checkin in checkins)
    has_today_habit_activity = any(_has_habit_log_for_date(habit, today) for habit in habits)
    include_today_in_progress = has_today_checkin or has_today_habit_activity
    progress_reference_day = today if include_today_in_progress else today - timedelta(days=1)

    tracked_days = min((progress_reference_day - week_start).days + 1, 7)
    tracked_days = max(tracked_days, 0)

    completed_habit_days = 0
    habit_items: list[WeeklyHabitProgress] = []
    total_possible_habit_days = 0
    for habit in habits:
        habit_tracking_start = max(week_start, habit.created_at.date())
        has_today_log = _has_habit_log_for_date(habit, today)
        habit_reference_day = today if has_today_log else progress_reference_day
        habit_tracking_end = min(habit_reference_day, week_end)
        habit_tracked_days = (
            (habit_tracking_end - habit_tracking_start).days + 1
            if habit_tracking_start <= habit_tracking_end
            else 0
        )
        completed_days = sum(
            1
            for log in habit.logs
            if week_start <= log.log_date <= week_end and log.done
        )
        completion_ratio = round(completed_days / habit_tracked_days, 2) if habit_tracked_days > 0 else 0.0
        completed_habit_days += completed_days
        total_possible_habit_days += habit_tracked_days
        habit_items.append(
            WeeklyHabitProgress(
                id=habit.id,
                title=habit.title,
                completed_days=completed_days,
                tracked_days=habit_tracked_days,
                completion_ratio=completion_ratio,
            )
        )

    habit_completion_ratio = (
        round(completed_habit_days / total_possible_habit_days, 2)
        if total_possible_habit_days > 0
        else 0.0
    )

    average_mood = (
        round(sum(checkin.mood_score for checkin in checkins) / len(checkins), 2)
        if checkins
        else None
    )
    average_energy = (
        round(sum(checkin.energy_score for checkin in checkins) / len(checkins), 2)
        if checkins
        else None
    )

    summary_text, summary_source = await generate_weekly_summary(
        week_start=week_start,
        week_end=week_end,
        checkins=checkins,
        habits=habit_items,
        average_mood=average_mood,
        average_energy=average_energy,
        completed_habit_days=completed_habit_days,
        active_habit_count=len(habits),
        tracked_days=tracked_days,
        habit_completion_ratio=habit_completion_ratio,
    )

    return (
        {
            "week_start": week_start,
            "week_end": week_end,
            "tracked_days": tracked_days,
            "checkin_count": len(checkins),
            "average_mood": average_mood,
            "average_energy": average_energy,
            "active_habit_count": len(habits),
            "completed_habit_days": completed_habit_days,
            "habit_completion_ratio": habit_completion_ratio,
            "summary_text": summary_text,
            "summary_source": summary_source,
        },
        checkins,
        habit_items,
    )


@router.get("/users/{telegram_id}/summary/week", response_model=WeeklySummaryResponse)
async def get_weekly_summary(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> WeeklySummaryResponse:
    summary_data, _, habit_items = await _collect_weekly_summary_data(telegram_id, session)
    return WeeklySummaryResponse(
        week_start=summary_data["week_start"],
        week_end=summary_data["week_end"],
        tracked_days=summary_data["tracked_days"],
        checkin_count=summary_data["checkin_count"],
        average_mood=summary_data["average_mood"],
        average_energy=summary_data["average_energy"],
        active_habit_count=summary_data["active_habit_count"],
        completed_habit_days=summary_data["completed_habit_days"],
        habit_completion_ratio=summary_data["habit_completion_ratio"],
        habits=habit_items,
        summary_text=summary_data["summary_text"],
        summary_source=summary_data["summary_source"],
    )


@router.get("/users/{telegram_id}/summary/week/chart")
async def get_weekly_summary_chart(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> Response:
    _, checkins, habit_items = await _collect_weekly_summary_data(telegram_id, session)
    chart_bytes = build_weekly_summary_chart(checkins=checkins, habits=habit_items)
    if not chart_bytes:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No weekly chart available.")

    return Response(content=chart_bytes, media_type="image/png")


@router.get("/users/{telegram_id}/summary/week/chart/state")
async def get_weekly_state_chart(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> Response:
    _, checkins, _ = await _collect_weekly_summary_data(telegram_id, session)
    chart_bytes = build_weekly_state_chart(checkins=checkins)
    if not chart_bytes:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No weekly state chart available.")
    return Response(content=chart_bytes, media_type="image/png")


@router.get("/users/{telegram_id}/summary/week/chart/habits")
async def get_weekly_habits_chart(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> Response:
    _, _, habit_items = await _collect_weekly_summary_data(telegram_id, session)
    chart_bytes = build_weekly_habits_chart(habits=habit_items)
    if not chart_bytes:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No weekly habits chart available.")
    return Response(content=chart_bytes, media_type="image/png")
