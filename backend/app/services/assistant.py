from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import current_user_date, current_user_week_range
from backend.app.models.assistant_message import AssistantMessage
from backend.app.models.daily_checkin import DailyCheckin
from backend.app.models.habit import Habit
from backend.app.models.user import User
from backend.app.services.groq import generate_text


def _history_to_prompt(messages: Sequence[AssistantMessage]) -> str:
    if not messages:
        return "История пока пустая."

    lines = []
    for message in messages:
        role = "Пользователь" if message.role == "user" else "MindTrack"
        lines.append(f"{role}: {message.content}")
    return "\n".join(lines)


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
    history: Sequence[AssistantMessage],
    habits: Sequence[Habit],
    today_checkin: DailyCheckin | None,
    week_checkins: Sequence[DailyCheckin],
) -> str:
    return (
        "Ты — MindTrack, спокойный wellness-ассистент в Telegram.\n"
        "Пиши строго по-русски и используй мужской род, если говоришь о себе.\n"
        "Отвечай тепло, кратко и по делу, без списков и без канцелярита.\n"
        "Обычно это 3-4 предложения.\n\n"
        f"Недавний диалог:\n{_history_to_prompt(history)}\n\n"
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
) -> tuple[list[AssistantMessage], list[Habit], DailyCheckin | None, list[DailyCheckin]]:
    history_result = await session.execute(
        select(AssistantMessage)
        .where(AssistantMessage.user_id == user.id)
        .order_by(AssistantMessage.created_at.desc(), AssistantMessage.id.desc())
        .limit(12)
    )
    history = list(reversed(history_result.scalars().all()))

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

    return history, habits, today_checkin, week_checkins


async def save_assistant_exchange(
    session: AsyncSession,
    *,
    user_id: int,
    user_text: str,
    assistant_text: str,
) -> None:
    session.add(
        AssistantMessage(
            user_id=user_id,
            role="user",
            content=user_text,
            content_type="text",
        )
    )
    session.add(
        AssistantMessage(
            user_id=user_id,
            role="assistant",
            content=assistant_text,
            content_type="text",
        )
    )
    await session.flush()


async def build_assistant_response(
    session: AsyncSession,
    user: User,
    *,
    text: str,
) -> tuple[str, str]:
    history, habits, today_checkin, week_checkins = await load_user_context(session, user)
    try:
        reply = _normalize_reply(
            await generate_text(
                _build_chat_prompt(
                    message_text=text,
                    history=history,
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
