from html import escape
from io import BytesIO

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, User as TelegramUser

from bot.app.keyboards.checkin import (
    build_energy_keyboard,
    build_mood_keyboard,
    build_note_keyboard,
    build_overwrite_keyboard,
)
from bot.app.keyboards.start_menu import build_start_menu_keyboard
from bot.app.services.backend_client import (
    generate_today_supportive_reply,
    get_today_checkin,
    get_user_habits,
    transcribe_voice_note,
    upsert_telegram_user,
    upsert_today_checkin,
)
from bot.app.services.chat_action import show_typing
from bot.app.states.checkin import CheckinState

router = Router()


def _current_checkin_summary(data: dict) -> str:
    mood = data.get("mood_score")
    energy = data.get("energy_score")
    note = data.get("note")
    summary = [
        "Текущий check-in за сегодня:",
        f"• Настроение: {mood if mood is not None else 'не выбрано'}",
        f"• Энергия: {energy if energy is not None else 'не выбрано'}",
    ]
    if note:
        summary.append(f"• Заметка: {note}")
    return "\n".join(summary)


async def start_checkin_flow(
    message: Message,
    state: FSMContext,
    user: TelegramUser,
) -> None:
    registration_ok = await upsert_telegram_user(user)
    if not registration_ok:
        await message.answer("Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️")
        return

    habits = await get_user_habits(user.id)
    if not habits:
        await message.answer("Сначала добавь хотя бы одну привычку в разделе «✍️ Мои привычки».")
        return

    existing_checkin = await get_today_checkin(user.id)
    await state.update_data(mood_score=None, energy_score=None, note=None)

    if existing_checkin is None:
        await state.set_state(CheckinState.choosing_mood)
        await message.answer("Какое у тебя сегодня настроение?", reply_markup=build_mood_keyboard())
        return

    await state.set_state(CheckinState.confirming_overwrite)
    await message.answer(
        "У тебя уже есть запись за сегодня.\n"
        f"{_current_checkin_summary(existing_checkin)}\n\n"
        "Хочешь обновить ее?",
        reply_markup=build_overwrite_keyboard(),
    )


@router.message(Command("checkin"))
async def cmd_checkin(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await start_checkin_flow(message, state, message.from_user)


@router.callback_query(CheckinState.confirming_overwrite, F.data == "checkin:overwrite:yes")
async def confirm_overwrite_yes(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(CheckinState.choosing_mood)
    if callback.message is not None:
        await callback.message.edit_text(
            "Хорошо, обновим запись.\n\nКакое у тебя сейчас настроение?",
            reply_markup=build_mood_keyboard(),
        )
    await callback.answer()


@router.callback_query(CheckinState.confirming_overwrite, F.data == "checkin:overwrite:no")
async def confirm_overwrite_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if callback.message is not None:
        await callback.message.edit_text("Ок, оставляю сегодняшний check-in без изменений.")
        await callback.message.answer(
            "Можно вернуться в меню.",
            reply_markup=build_start_menu_keyboard(),
        )
    await callback.answer("Без изменений.")


@router.callback_query(CheckinState.choosing_mood, F.data.startswith("checkin:mood:"))
async def choose_mood(callback: CallbackQuery, state: FSMContext) -> None:
    mood_score = int(callback.data.split(":")[-1])
    await state.update_data(mood_score=mood_score)

    if callback.message is not None:
        await callback.message.edit_text(
            f"Настроение: <b>{mood_score}</b>\n\nА какая у тебя сегодня энергия?",
            reply_markup=build_energy_keyboard(),
        )

    await state.set_state(CheckinState.choosing_energy)
    await callback.answer()


@router.callback_query(CheckinState.choosing_energy, F.data.startswith("checkin:energy:"))
async def choose_energy(callback: CallbackQuery, state: FSMContext) -> None:
    energy_score = int(callback.data.split(":")[-1])
    data = await state.get_data()
    mood_score = data.get("mood_score")
    await state.update_data(energy_score=energy_score)

    if callback.message is not None:
        await callback.message.edit_text(
            "Почти готово.\n"
            f"• Настроение: <b>{mood_score}</b>\n"
            f"• Энергия: <b>{energy_score}</b>\n\n"
            "Отправь короткую заметку текстом или нажми «Пропустить заметку».",
            reply_markup=build_note_keyboard(),
        )

    await state.set_state(CheckinState.entering_note)
    await callback.answer()


async def save_checkin(
    target_message: Message,
    state: FSMContext,
    user: TelegramUser,
    note: str | None,
) -> None:
    data = await state.get_data()
    mood_score = data.get("mood_score")
    energy_score = data.get("energy_score")
    if mood_score is None or energy_score is None:
        await target_message.answer("Check-in заполнен не полностью. Запусти /checkin еще раз.")
        await state.clear()
        return

    saved = await upsert_today_checkin(
        user.id,
        mood_score=mood_score,
        energy_score=energy_score,
        note=note,
    )
    if saved is None:
        await target_message.answer("Не удалось сохранить сегодняшний check-in. Попробуй еще раз через минуту.")
        return

    await state.clear()

    action_word = "сохранена" if saved.get("created", False) else "обновлена"
    lines = [
        "Check-in завершен! ✅",
        f"Сегодняшняя запись {action_word}.",
        f"• Настроение: <b>{saved['mood_score']}</b>",
        f"• Энергия: <b>{saved['energy_score']}</b>",
    ]
    if saved.get("note"):
        lines.append(f"• Заметка: {saved['note']}")

    await target_message.answer("\n".join(lines))

    supportive_reply = await generate_today_supportive_reply(user.id)
    if supportive_reply is not None:
        await target_message.answer(
            supportive_reply["reply_text"],
            reply_markup=build_start_menu_keyboard(),
        )
        return

    await target_message.answer(
        "Теперь можно выбрать, что делать дальше.",
        reply_markup=build_start_menu_keyboard(),
    )


@router.callback_query(CheckinState.entering_note, F.data == "checkin:note:skip")
async def skip_note(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer("Не удалось определить пользователя.", show_alert=True)
        return

    await callback.message.edit_text("Пропускаю заметку и сохраняю check-in...")
    await save_checkin(callback.message, state, callback.from_user, None)
    await callback.answer("Сохранено.")


@router.message(CheckinState.entering_note, F.text, ~F.text.startswith("/"))
async def save_note(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    note = (message.text or "").strip()
    if len(note) > 500:
        await message.answer("Пожалуйста, держи заметку короче 500 символов.")
        return

    await save_checkin(message, state, message.from_user, note or None)


@router.message(CheckinState.entering_note, F.voice)
async def save_voice_note(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.from_user is None or message.voice is None:
        await message.answer("Не удалось определить пользователя.")
        return

    file = await bot.get_file(message.voice.file_id)
    if not file.file_path:
        await message.answer("Не удалось скачать голосовое сообщение. Введи заметку текстом или нажми «Пропустить заметку».")
        return

    buffer = BytesIO()
    await bot.download_file(file.file_path, destination=buffer)
    async with show_typing(message):
        transcript = await transcribe_voice_note(
            buffer.getvalue(),
            filename=f"voice-note-{message.voice.file_unique_id}.ogg",
            content_type=message.voice.mime_type or "audio/ogg",
        )
    if transcript is None:
        await message.answer("Не удалось распознать это голосовое сообщение. Введи заметку вручную или нажми «Пропустить заметку».")
        return

    transcript_text = (transcript.get("transcript_text") or "").strip()
    if not transcript_text:
        await message.answer("Не удалось распознать речь в голосовом сообщении. Введи заметку вручную или нажми «Пропустить заметку».")
        return

    await message.answer(f"Голосовое сообщение распознано:\n<i>{escape(transcript_text)}</i>\n\nСохраняю check-in...")
    await save_checkin(message, state, message.from_user, transcript_text)
