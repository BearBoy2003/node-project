from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, User as TelegramUser

from bot.app.services.backend_client import get_weekly_summary, upsert_telegram_user

router = Router()


def build_weekly_summary_message(summary: dict) -> str:
    week_start = summary.get("week_start", "")
    week_end = summary.get("week_end", "")
    checkin_count = summary.get("checkin_count", 0)
    active_habit_count = summary.get("active_habit_count", 0)
    habit_completion_ratio = round(float(summary.get("habit_completion_ratio", 0.0)) * 100)
    summary_text = summary.get("summary_text", "").strip()

    return (
        f"Итоги недели\n"
        f"{week_start} - {week_end}\n\n"
        f"Check-in: {checkin_count}\n"
        f"Активные привычки: {active_habit_count}\n"
        f"Прогресс: {habit_completion_ratio}%\n\n"
        f"{summary_text}"
    )


async def send_weekly_summary(message: Message, user: TelegramUser) -> None:
    registration_ok = await upsert_telegram_user(user)
    if not registration_ok:
        await message.answer("Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️")
        return

    summary = await get_weekly_summary(user.id)
    if summary is None:
        await message.answer("Не удалось собрать итоги недели прямо сейчас. Попробуй позже.")
        return

    await message.answer(build_weekly_summary_message(summary))


@router.message(Command("summary"))
async def cmd_summary(message: Message) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await send_weekly_summary(message, message.from_user)
