from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, User as TelegramUser

from bot.app.keyboards.reminders import build_reminders_keyboard
from bot.app.services.backend_client import (
    get_reminder_settings,
    update_reminder_settings,
    upsert_telegram_user,
)

router = Router()


def _build_reminders_text(
    *,
    reminders_enabled: bool,
    checkin_reminder_hour: int,
    weekly_summary_enabled: bool,
    weekly_summary_hour: int,
    weekly_summary_weekday: int,
) -> str:
    status = "✅ Вкл" if reminders_enabled else "❌ Выкл"
    weekly_status = "✅ Вкл" if weekly_summary_enabled else "❌ Выкл"
    weekday_labels = {
        0: "понедельник",
        1: "вторник",
        2: "среду",
        3: "четверг",
        4: "пятницу",
        5: "субботу",
        6: "воскресенье",
    }
    return (
        f"Check-in: <b>{status}</b>\n"
        f"Каждый день около <b>{checkin_reminder_hour:02d}:00</b> по твоему часовому поясу.\n\n"
        f"Итоги недели: <b>{weekly_status}</b>\n"
        f"По <b>{weekday_labels.get(weekly_summary_weekday, 'воскресенье')}</b> около <b>{weekly_summary_hour:02d}:00</b>.\n\n"
        "Я отправляю не больше одного check-in напоминания в день и только если запись за сегодня еще не заполнена.\n"
        "Итоги недели приходят автоматически с коротким выводом и графиком."
    )


async def send_reminders_settings(message: Message, user: TelegramUser) -> None:
    registration_ok = await upsert_telegram_user(user)
    if not registration_ok:
        await message.answer("Сейчас не получается связаться с сервером. Попробуй чуть позже.")
        return

    settings = await get_reminder_settings(user.id)
    if settings is None:
        await message.answer("Сейчас не получилось загрузить настройки напоминаний. Попробуй позже.")
        return

    await message.answer(
        _build_reminders_text(
            reminders_enabled=settings["reminders_enabled"],
            checkin_reminder_hour=settings["checkin_reminder_hour"],
            weekly_summary_enabled=settings["weekly_summary_enabled"],
            weekly_summary_hour=settings["weekly_summary_hour"],
            weekly_summary_weekday=settings["weekly_summary_weekday"],
        ),
        reply_markup=build_reminders_keyboard(
            reminders_enabled=settings["reminders_enabled"],
            weekly_summary_enabled=settings["weekly_summary_enabled"],
        ),
    )


@router.message(Command("reminders"))
async def cmd_reminders(message: Message) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await send_reminders_settings(message, message.from_user)


@router.callback_query(F.data.startswith("reminders:toggle:"))
async def toggle_reminders(callback: CallbackQuery) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer("Не удалось определить пользователя.", show_alert=True)
        return

    toggle_value = callback.data.split(":")[-1]
    updated = await update_reminder_settings(
        callback.from_user.id,
        reminders_enabled=(toggle_value == "on"),
    )
    if updated is None:
        await callback.answer("Не получилось обновить настройки.", show_alert=True)
        return

    await callback.message.edit_text(
        _build_reminders_text(
            reminders_enabled=updated["reminders_enabled"],
            checkin_reminder_hour=updated["checkin_reminder_hour"],
            weekly_summary_enabled=updated["weekly_summary_enabled"],
            weekly_summary_hour=updated["weekly_summary_hour"],
            weekly_summary_weekday=updated["weekly_summary_weekday"],
        ),
        reply_markup=build_reminders_keyboard(
            reminders_enabled=updated["reminders_enabled"],
            weekly_summary_enabled=updated["weekly_summary_enabled"],
        ),
    )
    await callback.answer("Настройки обновлены.")


@router.callback_query(F.data.startswith("reminders:weekly:"))
async def toggle_weekly_summary(callback: CallbackQuery) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer("Не удалось определить пользователя.", show_alert=True)
        return

    toggle_value = callback.data.split(":")[-1]
    updated = await update_reminder_settings(
        callback.from_user.id,
        weekly_summary_enabled=(toggle_value == "on"),
    )
    if updated is None:
        await callback.answer("Не получилось обновить настройки.", show_alert=True)
        return

    await callback.message.edit_text(
        _build_reminders_text(
            reminders_enabled=updated["reminders_enabled"],
            checkin_reminder_hour=updated["checkin_reminder_hour"],
            weekly_summary_enabled=updated["weekly_summary_enabled"],
            weekly_summary_hour=updated["weekly_summary_hour"],
            weekly_summary_weekday=updated["weekly_summary_weekday"],
        ),
        reply_markup=build_reminders_keyboard(
            reminders_enabled=updated["reminders_enabled"],
            weekly_summary_enabled=updated["weekly_summary_enabled"],
        ),
    )
    await callback.answer("Настройки обновлены.")
