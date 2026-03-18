from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, User as TelegramUser

from bot.app.keyboards.habits_today import build_today_habits_keyboard
from bot.app.keyboards.start_menu import build_start_menu_keyboard
from bot.app.services.backend_client import get_today_habits, get_user_habits, update_today_habits, upsert_telegram_user
from bot.app.states.habits import TodayHabitsState

router = Router()


def habits_prompt(selected_ids: set[int], total: int) -> str:
    return (
        "Отметь привычки, которые удалось выполнить сегодня.\n"
        "Нажимай на кнопки ниже, чтобы включать и выключать выбор.\n\n"
        f"Отмечено: <b>{len(selected_ids)}</b>/{total}"
    )


async def start_today_habits_flow(
    message: Message,
    state: FSMContext,
    user: TelegramUser,
) -> None:
    registration_ok = await upsert_telegram_user(user)
    if not registration_ok:
        await message.answer("Сейчас не получается связаться с сервером. Попробуй еще раз через минуту. ⚠️")
        return

    active_habits = await get_user_habits(user.id)
    if not active_habits:
        await message.answer("Сначала добавь хотя бы одну привычку в разделе «✍️ Мои привычки».")
        return

    today_habits = await get_today_habits(user.id)
    if today_habits is None:
        await message.answer("Не удалось загрузить список привычек на сегодня.")
        return

    items = today_habits.get("items", [])
    selected_ids = {item["id"] for item in items if item.get("done")}

    await state.set_state(TodayHabitsState.choosing_habits)
    await state.update_data(today_habit_items=items, selected_habit_ids=sorted(selected_ids))
    await message.answer(
        habits_prompt(selected_ids, len(items)),
        reply_markup=build_today_habits_keyboard(items, selected_ids),
    )


@router.message(Command("habits"))
async def cmd_habits(message: Message, state: FSMContext) -> None:
    if message.from_user is None:
        await message.answer("Не удалось определить пользователя.")
        return

    await start_today_habits_flow(message, state, message.from_user)


@router.callback_query(TodayHabitsState.choosing_habits, F.data.startswith("habits:toggle:"))
async def toggle_today_habit(callback: CallbackQuery, state: FSMContext) -> None:
    habit_id = int(callback.data.split(":")[-1])
    data = await state.get_data()
    items = data.get("today_habit_items", [])
    selected_ids = set(data.get("selected_habit_ids", []))
    valid_ids = {item["id"] for item in items}
    if habit_id not in valid_ids:
        await callback.answer("Неизвестная привычка.", show_alert=True)
        return

    if habit_id in selected_ids:
        selected_ids.remove(habit_id)
    else:
        selected_ids.add(habit_id)

    await state.update_data(selected_habit_ids=sorted(selected_ids))
    if callback.message is not None:
        await callback.message.edit_text(
            habits_prompt(selected_ids, len(items)),
            reply_markup=build_today_habits_keyboard(items, selected_ids),
        )
    await callback.answer()


@router.callback_query(TodayHabitsState.choosing_habits, F.data == "habits:save")
async def save_today_habits(callback: CallbackQuery, state: FSMContext) -> None:
    if callback.from_user is None:
        await callback.answer("Не удалось определить пользователя.", show_alert=True)
        return

    data = await state.get_data()
    items = data.get("today_habit_items", [])
    selected_ids = sorted(set(data.get("selected_habit_ids", [])))

    saved = await update_today_habits(callback.from_user.id, selected_ids)
    if saved is None:
        await callback.answer("Не удалось сохранить привычки за сегодня.", show_alert=True)
        return

    await state.clear()
    completed_titles = [item["title"] for item in saved.get("items", []) if item.get("done")]
    if callback.message is not None:
        if completed_titles:
            text = "Готово, отметки сохранены:\n\n" + "\n".join(f"• {title}" for title in completed_titles)
        else:
            text = "Пока ни одна привычка не отмечена."
        await callback.message.edit_text(text)
        await callback.message.answer(
            "Теперь можно выбрать, что делать дальше.",
            reply_markup=build_start_menu_keyboard(),
        )
    await callback.answer("Сохранено.")
