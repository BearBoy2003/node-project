import asyncio
import contextlib
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.app.config import get_settings
from bot.app.handlers.assistant import router as assistant_router
from bot.app.handlers.checkin import router as checkin_router
from bot.app.handlers.common import router as common_router
from bot.app.handlers.habits import router as habits_router
from bot.app.handlers.reminders import router as reminders_router
from bot.app.handlers.summary import router as summary_router
from bot.app.services.reminder_loop import run_checkin_reminder_loop


async def main() -> None:
    settings = get_settings()
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is not set")

    logging.basicConfig(level=logging.INFO)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(common_router)
    dispatcher.include_router(checkin_router)
    dispatcher.include_router(habits_router)
    dispatcher.include_router(summary_router)
    dispatcher.include_router(reminders_router)
    dispatcher.include_router(assistant_router)
    reminder_task = asyncio.create_task(run_checkin_reminder_loop(bot))
    try:
        await dispatcher.start_polling(bot, polling_timeout=settings.polling_timeout)
    finally:
        reminder_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await reminder_task


if __name__ == "__main__":
    asyncio.run(main())
