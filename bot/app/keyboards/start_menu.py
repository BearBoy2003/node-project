from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

STARTMENU_CHECKIN_TEXT = "🌤 Самочувствие"
STARTMENU_HABITS_TEXT = "✅ Отметить привычки"
STARTMENU_SUMMARY_TEXT = "📊 Итоги недели"
STARTMENU_REMINDERS_TEXT = "⏰ Напоминания"
STARTMENU_SETUP_TEXT = "✍️ Мои привычки"
STARTMENU_HELP_TEXT = "❔ Помощь"


def build_start_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=STARTMENU_CHECKIN_TEXT),
                KeyboardButton(text=STARTMENU_HABITS_TEXT),
            ],
            [
                KeyboardButton(text=STARTMENU_SUMMARY_TEXT),
                KeyboardButton(text=STARTMENU_REMINDERS_TEXT),
            ],
            [
                KeyboardButton(text=STARTMENU_SETUP_TEXT),
                KeyboardButton(text=STARTMENU_HELP_TEXT),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выбери раздел",
    )
