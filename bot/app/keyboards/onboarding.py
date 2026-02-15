from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def build_habit_selection_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Добавить привычку", callback_data="habit:add_custom")],
            [InlineKeyboardButton(text="Сохранить", callback_data="habit:save")],
        ]
    )
