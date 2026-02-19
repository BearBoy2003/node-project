from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import current_user_date, current_user_week_range
from backend.app.models.daily_checkin import DailyCheckin
from backend.app.models.habit import Habit
from backend.app.models.user import User
from backend.app.services.groq import generate_text


def _build_habit_context(habits: Sequence[Habit]) -> str:
    if not habits:
        return "Активных привычек пока нет."
    return ", ".join(habit.title for habit in habits)


def _build_today_checkin_context(today_checkin: DailyCheckin | None) -> str:
    if today_checkin is None:
        return "Сегодняшний check-in пока не заполнен."
    parts = [
        f"Сегодняшний check-in: настроение {today_checkin.mood_score}/5, энергия {today_checkin.energy_score}/5.",
    ]
    if today_checkin.note:
        parts.append(f"Заметка: {today_checkin.note}")
    return " ".join(parts)


def _build_week_context(week_checkins: Sequence[DailyCheckin]) -> str:
    if not week_checkins:
        return "За эту неделю check-in пока нет."
    return f"За неделю заполнено check-in: {len(week_checkins)}."


def _build_chat_prompt(
    *,
    message_text: str,
    habits: Sequence[Habit],
    today_checkin: DailyCheckin | None,
    week_checkins: Sequence[DailyCheckin],
) -> str:
    return (
        "Ты — MindTrack, спокойный wellness-ассистент в Telegram.\n"
        "Пиши строго по-русски и используй мужской род, если говоришь о себе.\n"
        "Отвечай тепло, кратко и по делу, без списков и без канцелярита.\n"
        "Обычно это 3-4 предложения.\n\n"
        f"Активные привычки пользователя: {_build_habit_context(habits)}\n"
        f"{_build_today_checkin_context(today_checkin)}\n"
        f"{_build_week_context(week_checkins)}\n\n"
        f"Сообщение пользователя: {message_text}"
    )


def _normalize_reply(text: str, limit: int = 900) -> str:
    cleaned = " ".join(text.split()).strip()
    if not cleaned:
        return cleaned
    return cleaned[:limit].strip()


def _fallback_chat_reply() -> str:
    return (
        "Я тебя понял. Если хочешь, можем спокойно разобрать это через самочувствие, привычки "
        "или просто обсудить, что сейчас больше всего мешает."
    )


async def load_user_context(
    session: AsyncSession,
    user: User,
) -> tuple[list[Habit], DailyCheckin | None, list[DailyCheckin]]:
    habits_result = await session.execute(
        select(Habit)
        .where(Habit.user_id == user.id, Habit.is_active.is_(True))
        .order_by(Habit.title)
    )
    habits = habits_result.scalars().all()

    today = current_user_date(user)
    today_checkin_result = await session.execute(
        select(DailyCheckin).where(
            DailyCheckin.user_id == user.id,
            DailyCheckin.checkin_date == today,
        )
    )
    today_checkin = today_checkin_result.scalar_one_or_none()

    week_start, week_end = current_user_week_range(user)
    week_checkins_result = await session.execute(
        select(DailyCheckin)
        .where(
            DailyCheckin.user_id == user.id,
            DailyCheckin.checkin_date >= week_start,
            DailyCheckin.checkin_date <= week_end,
        )
        .order_by(DailyCheckin.checkin_date)
    )
    week_checkins = week_checkins_result.scalars().all()

    return habits, today_checkin, week_checkins


async def build_assistant_response(
    session: AsyncSession,
    user: User,
    *,
    text: str,
) -> tuple[str, str]:
    habits, today_checkin, week_checkins = await load_user_context(session, user)
    try:
        reply = _normalize_reply(
            await generate_text(
                _build_chat_prompt(
                    message_text=text,
                    habits=habits,
                    today_checkin=today_checkin,
                    week_checkins=week_checkins,
                ),
                temperature=0.7,
                max_tokens=300,
            )
        )
    except Exception:
        return _fallback_chat_reply(), "fallback"

    if not reply:
        return _fallback_chat_reply(), "fallback"

    return reply, "llm"
