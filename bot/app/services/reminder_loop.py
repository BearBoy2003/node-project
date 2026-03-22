import asyncio
import logging

from aiogram import Bot
from aiogram.types import BufferedInputFile

from bot.app.config import get_settings
from bot.app.services.backend_client import (
    get_due_checkin_reminders,
    get_due_weekly_summaries,
    get_weekly_habits_chart,
    get_weekly_state_chart,
    get_weekly_summary,
    mark_checkin_reminder_sent,
    mark_weekly_summary_sent,
)
from bot.app.services.weekly_summary_presenter import build_weekly_summary_message

logger = logging.getLogger(__name__)


def _build_checkin_reminder_text(first_name: str | None) -> str:
    greeting = f"{first_name}, " if first_name else ""
    return (
        f"{greeting}напоминаю про сегодняшний check-in. "
        "Если день уже немного размазался, это как раз хороший момент на минуту остановиться и отметить настроение, энергию и короткую заметку.\n\n"
        "Чтобы пройти его сейчас, просто отправь /checkin."
    )


async def run_checkin_reminder_loop(bot: Bot) -> None:
    settings = get_settings()

    while True:
        try:
            due_users = await get_due_checkin_reminders()
            for user in due_users:
                telegram_id = user["telegram_id"]
                try:
                    await bot.send_message(
                        telegram_id,
                        _build_checkin_reminder_text(user.get("first_name")),
                    )
                except Exception:
                    logger.exception("Could not send check-in reminder to user %s", telegram_id)
                    continue

                await mark_checkin_reminder_sent(telegram_id)

            due_weekly_users = await get_due_weekly_summaries()
            for user in due_weekly_users:
                telegram_id = user["telegram_id"]
                summary = await get_weekly_summary(telegram_id)
                if summary is None:
                    continue

                state_chart_bytes = await get_weekly_state_chart(telegram_id)
                habits_chart_bytes = await get_weekly_habits_chart(telegram_id)
                try:
                    if state_chart_bytes:
                        await bot.send_photo(
                            telegram_id,
                            BufferedInputFile(state_chart_bytes, filename="weekly_state.png"),
                        )
                    if habits_chart_bytes:
                        await bot.send_photo(
                            telegram_id,
                            BufferedInputFile(habits_chart_bytes, filename="weekly_habits.png"),
                        )
                    await bot.send_message(
                        telegram_id,
                        build_weekly_summary_message(summary),
                        parse_mode="HTML",
                    )
                except Exception:
                    logger.exception("Could not send weekly summary to user %s", telegram_id)
                    continue

                await mark_weekly_summary_sent(telegram_id)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Reminder loop iteration failed")

        await asyncio.sleep(settings.reminder_poll_interval)
