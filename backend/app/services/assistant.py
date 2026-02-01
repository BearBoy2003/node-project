from collections.abc import Sequence
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import current_user_date, current_user_week_range
from backend.app.models.assistant_message import AssistantMessage
from backend.app.models.daily_checkin import DailyCheckin
from backend.app.models.habit import Habit
from backend.app.models.user import User
from backend.app.models.user_profile import UserProfile
from backend.app.services.groq import generate_text, normalize_generated_text

ASSISTANT_SYSTEM_PROMPT = (
    "Ты — MindTrack, спокойный wellness-ассистент в Telegram. "
    "Пиши строго по-русски и используй мужской род, если говоришь о себе. "
    "Отвечай тепло, кратко и по делу, без списков и без канцелярита. "
    "Обычно это 3-4 предложения. "
    "Избегай однотипных вводных фраз вроде 'Я тебя понял', 'Понял тебя', 'Если хочешь'. "
    "Отвечай по теме последнего сообщения, а не повторяй весь контекст без необходимости. "
    "Не обещай несуществующие функции продукта. У тебя нет персональных будильников и настраиваемых напоминаний по конкретным привычкам или времени. "
    "Раздел напоминаний можно упоминать только если пользователь сам спрашивает про напоминания, забывчивость, расписание или регулярные сигналы."
)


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


def _profile_to_prompt(profile: UserProfile | None) -> str:
    if profile is None:
        return "Профиль пользователя пока пуст."

    parts: list[str] = []
    if profile.preferred_name:
        parts.append(f"имя: {profile.preferred_name}")
    if profile.age is not None:
        parts.append(f"возраст: {profile.age}")
    if profile.city:
        parts.append(f"город: {profile.city}")
    if profile.occupation:
        parts.append(f"род занятий: {profile.occupation}")

    if not parts:
        return "Профиль пользователя пока пуст."
    return "Профиль пользователя: " + "; ".join(parts) + "."


def _extract_profile_updates(text: str) -> dict[str, object]:
    normalized = " ".join(text.strip().split())
    lowered = normalized.lower()
    payload: dict[str, object] = {}

    if lowered.startswith("меня зовут "):
        payload["preferred_name"] = normalized[11:].strip(" .,!?:;\"'")
    elif lowered.startswith("я "):
        parts = normalized.split()
        if len(parts) == 2 and parts[1][:1].isupper():
            payload["preferred_name"] = parts[1].strip(" .,!?:;\"'")

    if lowered.startswith("мне "):
        age_part = lowered[4:].split(" ")[0]
        if age_part.isdigit():
            age = int(age_part)
            if 1 <= age <= 120:
                payload["age"] = age

    if lowered.startswith("я из "):
        payload["city"] = normalized[5:].strip(" .,!?:;\"'")
    elif lowered.startswith("живу в "):
        payload["city"] = normalized[7:].strip(" .,!?:;\"'")

    if lowered.startswith("я работаю "):
        payload["occupation"] = normalized[10:].strip(" .,!?:;\"'")
    elif lowered.startswith("я студент"):
        payload["occupation"] = "студент"
    elif lowered.startswith("я учусь "):
        payload["occupation"] = normalized[8:].strip(" .,!?:;\"'")

    return {key: value for key, value in payload.items() if value}


def _build_chat_prompt(
    *,
    message_text: str,
    history: Sequence[AssistantMessage],
    profile: UserProfile | None,
    habits: Sequence[Habit],
    today_checkin: DailyCheckin | None,
    week_checkins: Sequence[DailyCheckin],
) -> str:
    return (
        f"Недавний диалог:\n{_history_to_prompt(history)}\n\n"
        f"{_profile_to_prompt(profile)}\n"
        f"Активные привычки пользователя: {_build_habit_context(habits)}\n"
        f"{_build_today_checkin_context(today_checkin)}\n"
        f"{_build_week_context(week_checkins)}\n\n"
        f"{_response_style_hint(message_text)}\n"
        f"Сообщение пользователя: {message_text}"
    )


def _response_style_hint(message_text: str) -> str:
    lowered = " ".join(message_text.lower().split())
    short_replies = {"спасибо", "ок", "хорошо", "ясно", "понял", "поняла", "нормально"}
    if lowered in short_replies:
        return (
            "Стиль ответа: это короткая реплика пользователя. "
            "Ответь тоже коротко, в 1-2 предложения, без повторения большого совета заново."
        )

    if "что уме" in lowered or "что можешь" in lowered:
        return "Стиль ответа: перечисли только реальные возможности продукта и не выдумывай функции."

    return "Стиль ответа: ответь естественно, предметно и без шаблонного вступления."


def _wants_reminder_help(message_text: str) -> bool:
    lowered = " ".join(message_text.lower().split())
    reminder_keywords = (
        "напомин",
        "забыва",
        "забываю",
        "расписан",
        "по времени",
        "регулярно",
        "будиль",
        "сигнал",
    )
    return any(keyword in lowered for keyword in reminder_keywords)


def _remove_unsolicited_reminder_sentences(reply: str, message_text: str) -> str:
    if _wants_reminder_help(message_text):
        return reply

    sentences = re.split(r"(?<=[.!?])\s+", reply)
    filtered = [
        sentence
        for sentence in sentences
        if "напомин" not in sentence.lower() and "будиль" not in sentence.lower()
    ]
    cleaned = " ".join(part.strip() for part in filtered if part.strip())
    return cleaned or reply


def _fallback_chat_reply() -> str:
    return (
        "Я тебя понял. Если хочешь, можем спокойно разобрать это через самочувствие, привычки "
        "или просто обсудить, что сейчас больше всего мешает."
    )


async def load_user_context(
    session: AsyncSession,
    user: User,
) -> tuple[list[AssistantMessage], UserProfile | None, list[Habit], DailyCheckin | None, list[DailyCheckin]]:
    history_result = await session.execute(
        select(AssistantMessage)
        .where(AssistantMessage.user_id == user.id)
        .order_by(AssistantMessage.created_at.desc(), AssistantMessage.id.desc())
        .limit(12)
    )
    history = list(reversed(history_result.scalars().all()))

    profile_result = await session.execute(
        select(UserProfile).where(UserProfile.user_id == user.id)
    )
    profile = profile_result.scalar_one_or_none()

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

    return history, profile, habits, today_checkin, week_checkins


async def get_user_profile(session: AsyncSession, user_id: int) -> UserProfile | None:
    result = await session.execute(
        select(UserProfile).where(UserProfile.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def update_user_profile_fields(
    session: AsyncSession,
    user: User,
    *,
    preferred_name: str | None = None,
    age: int | None = None,
    city: str | None = None,
    occupation: str | None = None,
) -> None:
    profile = await get_user_profile(session, user.id)
    if profile is None:
        profile = UserProfile(user_id=user.id)
        session.add(profile)
        await session.flush()

    if preferred_name:
        profile.preferred_name = preferred_name
    if age is not None:
        profile.age = age
    if city:
        profile.city = city
    if occupation:
        profile.occupation = occupation


async def update_user_profile_from_text(
    session: AsyncSession,
    user: User,
    text: str,
) -> None:
    payload = _extract_profile_updates(text)
    if not payload:
        return

    await update_user_profile_fields(
        session,
        user,
        preferred_name=payload.get("preferred_name"),
        age=payload.get("age"),
        city=payload.get("city"),
        occupation=payload.get("occupation"),
    )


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
    history, profile, habits, today_checkin, week_checkins = await load_user_context(session, user)
    try:
        reply = normalize_generated_text(
            await generate_text(
                _build_chat_prompt(
                    message_text=text,
                    history=history,
                    profile=profile,
                    habits=habits,
                    today_checkin=today_checkin,
                    week_checkins=week_checkins,
                ),
                system_prompt=ASSISTANT_SYSTEM_PROMPT,
                temperature=0.7,
                max_tokens=300,
            ),
            limit=900,
        )
    except Exception:
        return _fallback_chat_reply(), "fallback"

    if not reply:
        return _fallback_chat_reply(), "fallback"

    reply = _remove_unsolicited_reminder_sentences(reply, text)
    return reply, "llm"
