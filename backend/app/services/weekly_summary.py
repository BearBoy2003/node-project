from datetime import date

from backend.app.models.daily_checkin import DailyCheckin
from backend.app.schemas.habit_logs import WeeklyHabitProgress
from backend.app.services.groq import generate_text, normalize_generated_text

WEEKLY_SUMMARY_SYSTEM_PROMPT = (
    "Ты — поддерживающий wellness-ассистент MindTrack в Telegram. "
    "Пиши строго по-русски. Если говоришь о себе, используй мужской род. "
    "Сделай короткую человеческую сводку по неделе: 2-4 предложения. "
    "Сначала дай одно точное наблюдение по неделе, затем короткий вывод или мягкий следующий шаг. "
    "Не перечисляй все цифры подряд и не используй списки."
)


def build_weekly_prompt(
    *,
    week_start: date,
    week_end: date,
    checkins: list[DailyCheckin],
    habits: list[WeeklyHabitProgress],
    average_mood: float | None,
    average_energy: float | None,
    completed_habit_days: int,
    active_habit_count: int,
    tracked_days: int,
    habit_completion_ratio: float,
) -> str:
    habit_lines = ", ".join(
        f"{habit.title}: {habit.completed_days}/{habit.tracked_days}"
        for habit in habits
    ) or "Нет активных привычек"

    return (
        f"Неделя: {week_start.isoformat()} - {week_end.isoformat()}\n"
        f"Количество check-in: {len(checkins)}\n"
        f"Среднее настроение: {average_mood if average_mood is not None else 'Нет данных'}\n"
        f"Средняя энергия: {average_energy if average_energy is not None else 'Нет данных'}\n"
        f"Дней в отслеживании: {tracked_days}\n"
        f"Активных привычек: {active_habit_count}\n"
        f"Выполнено привычек за неделю: {completed_habit_days}\n"
        f"Доля выполнения привычек: {habit_completion_ratio}\n"
        f"Детали по привычкам: {habit_lines}\n"
    )


def build_weekly_fallback() -> str:
    return (
        "Сейчас у меня не получилось собрать текстовую сводку по неделе. "
        "Попробуй запросить ее еще раз чуть позже."
    )


def normalize_summary_text(text: str) -> str:
    return normalize_generated_text(text, limit=420)


async def generate_weekly_summary(
    *,
    week_start: date,
    week_end: date,
    checkins: list[DailyCheckin],
    habits: list[WeeklyHabitProgress],
    average_mood: float | None,
    average_energy: float | None,
    completed_habit_days: int,
    active_habit_count: int,
    tracked_days: int,
    habit_completion_ratio: float,
) -> tuple[str, str]:
    if not checkins and active_habit_count == 0:
        return (
            "За эту неделю у тебя пока нет ни check-in, ни настроенных привычек. "
            "Начни с одного простого шага, и здесь появится понятная сводка.",
            "fallback",
        )

    fallback = build_weekly_fallback()
    try:
        summary = normalize_summary_text(
            await generate_text(
                build_weekly_prompt(
                    week_start=week_start,
                    week_end=week_end,
                    checkins=checkins,
                    habits=habits,
                    average_mood=average_mood,
                    average_energy=average_energy,
                    completed_habit_days=completed_habit_days,
                    active_habit_count=active_habit_count,
                    tracked_days=tracked_days,
                    habit_completion_ratio=habit_completion_ratio,
                ),
                system_prompt=WEEKLY_SUMMARY_SYSTEM_PROMPT,
            )
        )
    except Exception:
        return fallback, "fallback"

    if not summary:
        return fallback, "fallback"
    return summary, "llm"
