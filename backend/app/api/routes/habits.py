from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db import get_db_session
from backend.app.models.habit import Habit
from backend.app.models.user import User
from backend.app.schemas.habits import (
    HabitListResponse,
    HabitReplaceRequest,
    HabitResponse,
)

router = APIRouter(tags=["habits"])


def normalize_habit_titles(items: list[str]) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()

    for item in items:
        title = " ".join(item.strip().split())
        if not title:
            continue

        key = title.casefold()
        if key in seen:
            continue

        seen.add(key)
        cleaned.append(title)

    return cleaned


async def get_user_by_telegram_id(telegram_id: int, session: AsyncSession) -> User:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found. Call /users/upsert first.",
        )
    return user


@router.get("/users/{telegram_id}/habits", response_model=HabitListResponse)
async def get_user_habits(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> HabitListResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    result = await session.execute(
        select(Habit).where(Habit.user_id == user.id, Habit.is_active.is_(True)).order_by(Habit.title)
    )
    habits = result.scalars().all()
    return HabitListResponse(items=[HabitResponse(id=habit.id, title=habit.title, is_active=habit.is_active) for habit in habits])


@router.put("/users/{telegram_id}/habits", response_model=HabitListResponse)
async def replace_user_habits(
    telegram_id: int,
    payload: HabitReplaceRequest,
    session: AsyncSession = Depends(get_db_session),
) -> HabitListResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    normalized_titles = normalize_habit_titles(payload.habits)
    if not normalized_titles:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one non-empty habit is required.",
        )

    result = await session.execute(select(Habit).where(Habit.user_id == user.id))
    existing_habits = result.scalars().all()
    existing_by_title = {habit.title.casefold(): habit for habit in existing_habits}
    selected_keys = {title.casefold() for title in normalized_titles}

    for habit in existing_habits:
        habit.is_active = habit.title.casefold() in selected_keys

    for title in normalized_titles:
        key = title.casefold()
        if key in existing_by_title:
            existing_by_title[key].title = title
            existing_by_title[key].is_active = True
            continue

        session.add(Habit(user_id=user.id, title=title, is_active=True))

    await session.commit()

    refreshed = await session.execute(
        select(Habit).where(Habit.user_id == user.id, Habit.is_active.is_(True)).order_by(Habit.title)
    )
    habits = refreshed.scalars().all()
    return HabitListResponse(items=[HabitResponse(id=habit.id, title=habit.title, is_active=habit.is_active) for habit in habits])
