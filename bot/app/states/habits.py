from aiogram.fsm.state import State, StatesGroup


class TodayHabitsState(StatesGroup):
    choosing_habits = State()
