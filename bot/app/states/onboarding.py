from aiogram.fsm.state import State, StatesGroup


class OnboardingState(StatesGroup):
    choosing_habits = State()
    entering_custom_habit = State()
