from html import escape
from io import BytesIO

from aiogram import Bot, F, Router
from aiogram.filters.state import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from bot.app.services.backend_client import send_assistant_message, transcribe_voice_note, upsert_telegram_user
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


@router.message(StateFilter(None), F.voice)
async def freeform_voice(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.from_user is None or message.voice is None:
        return

    registration_ok = await upsert_telegram_user(message.from_user)
    if not registration_ok:
        await message.answer("Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️")
        return

    file = await bot.get_file(message.voice.file_id)
    if not file.file_path:
        await message.answer("Не удалось скачать голосовое сообщение. Попробуй отправить его еще раз или напиши текстом.")
        return

    buffer = BytesIO()
    await bot.download_file(file.file_path, destination=buffer)
    async with show_typing(message):
        transcript = await transcribe_voice_note(
            buffer.getvalue(),
            filename=f"assistant-voice-{message.voice.file_unique_id}.ogg",
            content_type=message.voice.mime_type or "audio/ogg",
        )
    if transcript is None:
        await message.answer(
            "Не получилось распознать голосовое сообщение. Попробуй отправить его еще раз или просто напиши текстом."
        )
        return

    transcript_text = transcript.get("transcript_text", "").strip()
    if not transcript_text:
        await message.answer(
            "Я не смог уверенно распознать речь в голосовом. Попробуй отправить его еще раз или напиши текстом."
        )
        return

    await message.answer(
        f"Я распознал это так:\n<i>{escape(transcript_text)}</i>\n\nСейчас подумаю и отвечу по сути."
    )
    async with show_typing(message):
        result = await send_assistant_message(
            message.from_user.id,
            text=transcript_text,
            content_type="voice_transcript",
        )
    if result is None:
        await message.answer(
            "Я услышал твою мысль, но сейчас не могу собрать нормальный ответ. "
            "Попробуй еще раз чуть позже или напиши текстом."
        )
        return

    reply_text = (result.get("reply_text") or "").strip()
    if reply_text:
        await message.answer(reply_text)
