from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

MOOD_OPTIONS = [
    ("1", "😞 1"),
    ("2", "😕 2"),
    ("3", "😐 3"),
    ("4", "🙂 4"),
    ("5", "😄 5"),
]

ENERGY_OPTIONS = [
    ("1", "🪫 1"),
    ("2", "😴 2"),
    ("3", "😐 3"),
    ("4", "⚡ 4"),
    ("5", "🔥 5"),
]


def _build_score_keyboard(prefix: str, options: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(text=label, callback_data=f"checkin:{prefix}:{value}")
            for value, label in options
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_mood_keyboard() -> InlineKeyboardMarkup:
    return _build_score_keyboard("mood", MOOD_OPTIONS)


def build_energy_keyboard() -> InlineKeyboardMarkup:
    return _build_score_keyboard("energy", ENERGY_OPTIONS)


def build_note_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Пропустить заметку", callback_data="checkin:note:skip")]
        ]
    )


def build_overwrite_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Обновить", callback_data="checkin:overwrite:yes"),
                InlineKeyboardButton(text="Оставить как есть", callback_data="checkin:overwrite:no"),
            ]
        ]
    )
