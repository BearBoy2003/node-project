from aiogram.fsm.state import State, StatesGroup


class OnboardingState(StatesGroup):
    choosing_habits = State()
    entering_custom_habit = State()
    editing_custom_habit = State()


class ProfileOnboardingState(StatesGroup):
    waiting_for_name = State()
    waiting_for_age = State()
    waiting_for_city = State()
    waiting_for_occupation = State()
