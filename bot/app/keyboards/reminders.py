from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def build_reminders_keyboard(*, reminders_enabled: bool, weekly_summary_enabled: bool) -> InlineKeyboardMarkup:
    toggle_text = "Check-in: выключить" if reminders_enabled else "Check-in: включить"
    toggle_value = "off" if reminders_enabled else "on"
    weekly_text = "Итоги недели: выключить" if weekly_summary_enabled else "Итоги недели: включить"
    weekly_value = "off" if weekly_summary_enabled else "on"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=toggle_text,
                    callback_data=f"reminders:toggle:{toggle_value}",
                )
            ],
            [
                InlineKeyboardButton(
                    text=weekly_text,
                    callback_data=f"reminders:weekly:{weekly_value}",
                )
            ],
        ]
    )
