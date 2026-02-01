from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def build_today_habits_keyboard(items: list[dict], selected_ids: set[int]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for item in items:
        marker = "✅ " if item["id"] in selected_ids else ""
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{marker}{item['title']}",
                    callback_data=f"habits:toggle:{item['id']}",
                )
            ]
        )

    rows.append([InlineKeyboardButton(text="Сохранить", callback_data="habits:save")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
