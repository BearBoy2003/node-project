from aiogram import F, Router
from aiogram.filters.state import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.app.services.backend_client import send_assistant_message, upsert_telegram_user
from bot.app.services.chat_action import show_typing

router = Router()


@router.message(StateFilter(None), F.text)
async def freeform_text(message: Message, state: FSMContext) -> None:
    if message.from_user is None or not message.text:
        return
    if message.text.startswith("/"):
        return

    registration_ok = await upsert_telegram_user(message.from_user)
    if not registration_ok:
        await message.answer("Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️")
        return

    async with show_typing(message):
        result = await send_assistant_message(
            message.from_user.id,
            text=message.text,
            content_type="text",
        )
    if result is None:
        await message.answer(
            "Сейчас у меня не получается нормально ответить. "
            "Попробуй написать чуть позже или воспользуйся одной из команд: /checkin, /habits."
        )
        return

    reply_text = (result.get("reply_text") or "").strip()
    if reply_text:
        await message.answer(reply_text)
