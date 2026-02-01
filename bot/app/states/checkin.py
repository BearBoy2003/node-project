from aiogram.fsm.state import State, StatesGroup


class CheckinState(StatesGroup):
    confirming_overwrite = State()
    choosing_mood = State()
    choosing_energy = State()
    entering_note = State()
