from backend.app.models.daily_checkin import DailyCheckin
from backend.app.models.habit import Habit
from backend.app.services.groq import generate_text
from backend.app.services.response_guard import has_feminine_self_reference, has_latin_letters
from shared.habits import translate_habit_title


def _note_context(note: str | None) -> str:
    cleaned = " ".join((note or "").split()).strip()
    if not cleaned:
        return "без заметки"
    if len(cleaned) <= 140:
        return cleaned
    return cleaned[:137].rstrip() + "..."


def _state_hint(checkin: DailyCheckin) -> str:
    if checkin.mood_score <= 2 and checkin.energy_score <= 2:
        return "низкое настроение и мало сил"
    if checkin.mood_score <= 2:
        return "тяжелое настроение"
    if checkin.energy_score <= 2:
        return "сильная усталость или нехватка сил"
    if checkin.mood_score >= 4 and checkin.energy_score >= 4:
        return "ровное хорошее состояние и достаточно энергии"
    return "смешанное состояние без явного перекоса"


def build_prompt(checkin: DailyCheckin, habits: list[Habit]) -> str:
    habit_titles = ", ".join(translate_habit_title(habit.title) for habit in habits) if habits else "Нет активных привычек"
    note = _note_context(checkin.note)
    return (
        "Ты — поддерживающий wellness-ассистент MindTrack в Telegram.\n"
        "Пиши строго по-русски.\n"
        "Если говоришь о себе, используй мужской род.\n"
        "Ответ должен быть коротким, живым и конкретным: обычно 2-4 предложения.\n"
        "Сначала коротко назови, как выглядит состояние пользователя по смыслу, потом дай один мягкий и реалистичный следующий шаг.\n"
        "Не используй списки.\n\n"
        f"Смысловая оценка состояния: {_state_hint(checkin)}\n"
        f"Сегодняшняя оценка настроения: {checkin.mood_score}/5\n"
        f"Сегодняшняя оценка энергии: {checkin.energy_score}/5\n"
        f"Сегодняшняя заметка: {note}\n"
        f"Активные привычки: {habit_titles}\n"
    )


def build_fallback_reply(_: DailyCheckin, __: list[Habit]) -> str:
    return (
        "Сейчас у меня не получилось собрать нормальный отклик на этот check-in. "
        "Попробуй отправить его еще раз чуть позже."
    )


def normalize_reply(text: str) -> str:
    cleaned = " ".join(text.split())
    if not cleaned:
        return cleaned
    return cleaned[:500].strip()


async def generate_supportive_reply(checkin: DailyCheckin, habits: list[Habit]) -> tuple[str, str]:
    fallback = build_fallback_reply(checkin, habits)
    try:
        reply = normalize_reply(await generate_text(build_prompt(checkin, habits)))
    except Exception:
        return fallback, "fallback"

    if not reply or has_latin_letters(reply) or has_feminine_self_reference(reply):
        return fallback, "fallback"

    return reply, "llm"
