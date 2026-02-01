from aiogram import Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, Message, User as TelegramUser

from bot.app.services.backend_client import (
    get_weekly_summary,
    get_weekly_habits_chart,
    get_weekly_state_chart,
    upsert_telegram_user,
)
from bot.app.services.weekly_summary_presenter import build_weekly_summary_message

router = Router()


async def send_weekly_summary(message: Message, user: TelegramUser) -> None:
    registration_ok = await upsert_telegram_user(user)
    if not registration_ok:
        await message.answer("Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️")
        return

    summary = await get_weekly_summary(user.id)
    if summary is None:
        await message.answer("Не удалось собрать итоги недели прямо сейчас. Попробуй позже.")
        return

    state_chart_bytes = await get_weekly_state_chart(user.id)
    habits_chart_bytes = await get_weekly_habits_chart(user.id)
    if state_chart_bytes:
        await message.answer_photo(
            BufferedInputFile(state_chart_bytes, filename="weekly-state.png"),
        )
    if habits_chart_bytes:
        await message.answer_photo(
            BufferedInputFile(habits_chart_bytes, filename="weekly-habits.png"),
        )

    await message.answer(build_weekly_summary_message(summary), parse_mode="HTML")


@router.message(Command("summary"))
async def cmd_summary(message: Message) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await send_weekly_summary(message, message.from_user)
