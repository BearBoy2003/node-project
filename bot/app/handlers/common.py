from io import BytesIO

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.app.handlers.checkin import start_checkin_flow
from bot.app.keyboards.onboarding import build_habit_selection_keyboard
from bot.app.keyboards.start_menu import (
    STARTMENU_CHECKIN_TEXT,
    STARTMENU_HABITS_TEXT,
    STARTMENU_HELP_TEXT,
    STARTMENU_REMINDERS_TEXT,
    STARTMENU_SUMMARY_TEXT,
    STARTMENU_SETUP_TEXT,
    build_start_menu_keyboard,
)
from bot.app.handlers.habits import start_today_habits_flow
from bot.app.handlers.reminders import send_reminders_settings
from bot.app.handlers.summary import send_weekly_summary
from bot.app.services.backend_client import (
    get_assistant_profile,
    get_user_habits,
    replace_user_habits,
    transcribe_voice_note,
    update_assistant_profile,
    upsert_telegram_user,
)
from bot.app.services.chat_action import show_typing
from bot.app.states.onboarding import OnboardingState, ProfileOnboardingState
from shared.constants import APP_NAME

router = Router()


def onboarding_prompt(items: list[str]) -> str:
    items_count = len(items)
    habits_block = "\n".join(f"• {title}" for title in items) if items else "• Пока список пуст"
    return (
        "Собери список привычек, которые хочешь отслеживать.\n"
        "Сейчас можно добавить до 10 привычек.\n\n"
        f"В списке: <b>{items_count}</b>/10\n"
        f"{habits_block}"
    )


async def _save_onboarding_habit_title(
    message: Message,
    state: FSMContext,
    *,
    raw_title: str,
    editing_index: int | None = None,
) -> None:
    title = " ".join(raw_title.split()).strip()
    if not title:
        await message.answer("Привычка не должна быть пустой. Попробуй еще раз.")
        return

    data = await state.get_data()
    items = list(data.get("onboarding_habits", []))
    existing_titles = {
        item.casefold()
        for index, item in enumerate(items)
        if index != editing_index
    }
    if title.casefold() in existing_titles:
        await message.answer("Такая привычка уже есть в списке.")
        return
    if editing_index is None and len(items) >= 10:
        await message.answer("Сейчас в списке уже 10 привычек.")
        return

    if editing_index is None:
        items.append(title)
    else:
        items[editing_index] = title
    await state.set_state(OnboardingState.choosing_habits)
    await state.update_data(onboarding_habits=items, editing_habit_index=None)
    await message.answer(
        onboarding_prompt(items),
        reply_markup=build_habit_selection_keyboard(items),
    )


async def send_start_menu(message: Message) -> None:
    await message.answer(
        f"Добро пожаловать в {APP_NAME}! 🌿\n\n"
        "Я помогу замечать свое состояние, вести привычки и видеть, как проходит неделя.\n\n"
        "Выбери действие в меню ниже.",
        reply_markup=build_start_menu_keyboard(),
    )


async def send_help_message(message: Message) -> None:
    await message.answer(
        "Что здесь можно делать:\n\n"
        "/start — открыть главное меню\n"
        "/profile — заполнить данные о себе\n"
        "/setup — собрать список привычек\n"
        "/habits — отметить привычки за сегодня\n"
        "/checkin — пройти check-in за сегодня\n"
        "/summary — посмотреть короткие итоги недели\n"
        "/reminders — настроить check-in и weekly summary уведомления\n"
        "/help — открыть эту справку"
    )


def _profile_is_empty(profile: dict | None) -> bool:
    if profile is None:
        return True

    return not any(
        [
            profile.get("preferred_name"),
            profile.get("age"),
            profile.get("city"),
            profile.get("occupation"),
        ]
    )


async def start_profile_onboarding(message: Message, state: FSMContext) -> None:
    await state.set_state(ProfileOnboardingState.waiting_for_name)
    await state.update_data(profile_onboarding={})
    await message.answer(
        f"Добро пожаловать в {APP_NAME}! 🌿\n\n"
        "Давай быстро познакомимся, чтобы ответы были точнее и ощущались более личными :)\n\n"
        "Как мне к тебе обращаться?"
    )


async def _finish_profile_onboarding(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    profile_data = dict(data.get("profile_onboarding", {}))
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    saved = await update_assistant_profile(
        message.from_user.id,
        preferred_name=profile_data.get("preferred_name"),
        age=profile_data.get("age"),
        city=profile_data.get("city"),
        occupation=profile_data.get("occupation"),
    )
    if saved is None:
        await message.answer("Не удалось сохранить данные профиля. Попробуй еще раз позже.")
        return

    await state.clear()
    await send_start_menu(message)


async def start_onboarding_flow(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    registration_ok = await upsert_telegram_user(message.from_user)
    if not registration_ok:
        await message.answer(
            "Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️"
        )
        return

    existing_habits = await get_user_habits(message.from_user.id)
    await state.set_state(OnboardingState.choosing_habits)
    await state.update_data(onboarding_habits=existing_habits)
    await message.answer(
        onboarding_prompt(existing_habits),
        reply_markup=build_habit_selection_keyboard(existing_habits),
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    registration_ok = await upsert_telegram_user(message.from_user)
    if not registration_ok:
        await message.answer(
            "Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️"
        )
        return

    profile = await get_assistant_profile(message.from_user.id)
    if _profile_is_empty(profile):
        await start_profile_onboarding(message, state)
        return

    await send_start_menu(message)


@router.message(Command("profile"))
async def cmd_profile(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    registration_ok = await upsert_telegram_user(message.from_user)
    if not registration_ok:
        await message.answer(
            "Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️"
        )
        return

    await start_profile_onboarding(message, state)


@router.message(Command("setup"))
async def cmd_setup(message: Message, state: FSMContext) -> None:
    await start_onboarding_flow(message, state)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await send_help_message(message)


@router.message(F.text == STARTMENU_SETUP_TEXT)
async def start_menu_setup_button(message: Message, state: FSMContext) -> None:
    await start_onboarding_flow(message, state)


@router.message(F.text == STARTMENU_HABITS_TEXT)
async def start_menu_habits_button(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await start_today_habits_flow(message, state, message.from_user)


@router.message(F.text == STARTMENU_CHECKIN_TEXT)
async def start_menu_checkin_button(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await start_checkin_flow(message, state, message.from_user)


@router.message(F.text == STARTMENU_SUMMARY_TEXT)
async def start_menu_summary_button(message: Message) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await send_weekly_summary(message, message.from_user)


@router.message(F.text == STARTMENU_REMINDERS_TEXT)
async def start_menu_reminders_button(message: Message) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await send_reminders_settings(message, message.from_user)


@router.message(F.text == STARTMENU_HELP_TEXT)
async def start_menu_help_button(message: Message) -> None:
    await send_help_message(message)


@router.callback_query(OnboardingState.choosing_habits, F.data == "habit:add_custom")
async def add_custom_habit(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(OnboardingState.entering_custom_habit)
    await callback.answer()
    if callback.message is not None:
        await callback.message.answer("Напиши новую привычку одним сообщением.")


@router.callback_query(OnboardingState.choosing_habits, F.data.startswith("habit:edit:"))
async def edit_custom_habit(callback: CallbackQuery, state: FSMContext) -> None:
    index = int(callback.data.split(":")[-1])
    data = await state.get_data()
    items = list(data.get("onboarding_habits", []))
    if not 0 <= index < len(items):
        await callback.answer("Не удалось найти привычку.", show_alert=True)
        return

    await state.set_state(OnboardingState.editing_custom_habit)
    await state.update_data(editing_habit_index=index)
    await callback.answer()
    if callback.message is not None:
        await callback.message.answer(f"Отправь новое название для привычки «{items[index]}».")


@router.callback_query(OnboardingState.choosing_habits, F.data.startswith("habit:delete:"))
async def delete_custom_habit(callback: CallbackQuery, state: FSMContext) -> None:
    index = int(callback.data.split(":")[-1])
    data = await state.get_data()
    items = list(data.get("onboarding_habits", []))
    if not 0 <= index < len(items):
        await callback.answer("Не удалось найти привычку.", show_alert=True)
        return

    removed_title = items.pop(index)
    await state.update_data(onboarding_habits=items)
    await callback.answer(f"Удалил: {removed_title}")
    if callback.message is not None:
        await callback.message.edit_text(
            onboarding_prompt(items),
            reply_markup=build_habit_selection_keyboard(items),
        )


@router.message(OnboardingState.entering_custom_habit, F.text, ~F.text.startswith("/"))
async def onboarding_custom_habit_text(message: Message, state: FSMContext) -> None:
    await _save_onboarding_habit_title(message, state, raw_title=message.text or "")


@router.message(OnboardingState.entering_custom_habit, F.voice)
async def onboarding_custom_habit_voice(message: Message, state: FSMContext, bot: Bot) -> None:
    if message.from_user is None or message.voice is None:
        await message.answer("Не удалось определить пользователя.")
        return

    file = await bot.get_file(message.voice.file_id)
    if not file.file_path:
        await message.answer("Не удалось скачать голосовое сообщение. Напиши привычку текстом.")
        return

    buffer = BytesIO()
    await bot.download_file(file.file_path, destination=buffer)
    async with show_typing(message):
        transcript = await transcribe_voice_note(
            buffer.getvalue(),
            filename=f"habit-title-{message.voice.file_unique_id}.ogg",
            content_type=message.voice.mime_type or "audio/ogg",
        )
    if transcript is None:
        await message.answer("Не удалось распознать голосовое сообщение. Напиши привычку текстом.")
        return

    transcript_text = (transcript.get("transcript_text") or "").strip()
    if not transcript_text:
        await message.answer("Не удалось распознать название привычки. Напиши его текстом.")
        return

    await message.answer(f"Я услышал это так: <i>{transcript_text}</i>")
    await _save_onboarding_habit_title(message, state, raw_title=transcript_text)


@router.message(OnboardingState.editing_custom_habit, F.text, ~F.text.startswith("/"))
async def onboarding_edit_habit_text(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    editing_index = data.get("editing_habit_index")
    if editing_index is None:
        await state.set_state(OnboardingState.choosing_habits)
        await message.answer("Не удалось определить привычку для редактирования.")
        return

    await _save_onboarding_habit_title(
        message,
        state,
        raw_title=message.text or "",
        editing_index=editing_index,
    )


@router.callback_query(OnboardingState.choosing_habits, F.data == "habit:save")
async def save_habits(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user is None:
        await callback.answer("Не удалось определить пользователя.", show_alert=True)
        return

    data = await state.get_data()
    items = list(data.get("onboarding_habits", []))
    if not items:
        await callback.answer("Добавь хотя бы одну привычку.", show_alert=True)
        return

    saved = await replace_user_habits(callback.from_user.id, items)
    if not saved:
        await callback.answer("Не удалось сохранить привычки.", show_alert=True)
        return

    await state.clear()
    if callback.message is not None:
        await callback.message.edit_text(
            "Готово, привычки сохранены.\n\n"
            + "\n".join(f"• {title}" for title in items)
        )
        await callback.message.answer(
            "Теперь можно вернуться в меню.",
            reply_markup=build_start_menu_keyboard(),
        )
    await callback.answer("Сохранено.")


@router.message(ProfileOnboardingState.waiting_for_name, F.text, ~F.text.startswith("/"))
async def profile_name_step(message: Message, state: FSMContext) -> None:
    value = " ".join((message.text or "").split()).strip()
    if not value:
        await message.answer("Имя не должно быть пустым. Попробуй еще раз.")
        return

    await state.update_data(profile_onboarding={"preferred_name": value})
    await state.set_state(ProfileOnboardingState.waiting_for_age)
    await message.answer("Сколько тебе лет? Если не хочешь отвечать, напиши «Пропустить».")


@router.message(ProfileOnboardingState.waiting_for_age, F.text, ~F.text.startswith("/"))
async def profile_age_step(message: Message, state: FSMContext) -> None:
    value = " ".join((message.text or "").split()).strip()
    data = await state.get_data()
    profile_data = dict(data.get("profile_onboarding", {}))

    if value.casefold() != "пропустить":
        if not value.isdigit():
            await message.answer("Я жду возраст числом, например 22. Или напиши «Пропустить».")
            return
        age = int(value)
        if not 1 <= age <= 120:
            await message.answer("Возраст должен быть в диапазоне от 1 до 120.")
            return
        profile_data["age"] = age

    await state.update_data(profile_onboarding=profile_data)
    await state.set_state(ProfileOnboardingState.waiting_for_city)
    await message.answer("В каком ты городе? Если не хочешь отвечать, напиши «Пропустить».")


@router.message(ProfileOnboardingState.waiting_for_city, F.text, ~F.text.startswith("/"))
async def profile_city_step(message: Message, state: FSMContext) -> None:
    value = " ".join((message.text or "").split()).strip()
    data = await state.get_data()
    profile_data = dict(data.get("profile_onboarding", {}))

    if value.casefold() != "пропустить" and value:
        profile_data["city"] = value

    await state.update_data(profile_onboarding=profile_data)
    await state.set_state(ProfileOnboardingState.waiting_for_occupation)
    await message.answer("Чем ты сейчас занимаешься? Если не хочешь отвечать, напиши «Пропустить».")


@router.message(ProfileOnboardingState.waiting_for_occupation, F.text, ~F.text.startswith("/"))
async def profile_occupation_step(message: Message, state: FSMContext) -> None:
    value = " ".join((message.text or "").split()).strip()
    data = await state.get_data()
    profile_data = dict(data.get("profile_onboarding", {}))

    if value.casefold() != "пропустить" and value:
        profile_data["occupation"] = value

    await state.update_data(profile_onboarding=profile_data)
    await _finish_profile_onboarding(message, state)
