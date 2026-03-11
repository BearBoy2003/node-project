from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def build_habit_selection_keyboard(items: list[str] | None = None) -> InlineKeyboardMarkup:
    inline_keyboard: list[list[InlineKeyboardButton]] = []
    for index, item in enumerate(items or []):
        inline_keyboard.append(
            [
                InlineKeyboardButton(text=f"✏️ {item}", callback_data=f"habit:edit:{index}"),
                InlineKeyboardButton(text="🗑", callback_data=f"habit:delete:{index}"),
            ]
        )

    inline_keyboard.extend(
        [
            [InlineKeyboardButton(text="Добавить привычку", callback_data="habit:add_custom")],
            [InlineKeyboardButton(text="Сохранить", callback_data="habit:save")],
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=inline_keyboard)
