from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from bot.app.keyboards.start_menu import build_start_menu_keyboard
from shared.constants import APP_NAME

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        f"Добро пожаловать в {APP_NAME}! 🌿\n\n"
        "Я помогу отслеживать привычки и самочувствие в Telegram.\n\n"
        "Выбери действие в меню ниже.",
        reply_markup=build_start_menu_keyboard(),
    )
