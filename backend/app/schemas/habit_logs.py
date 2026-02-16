from datetime import date

from pydantic import BaseModel


class TodayHabitItem(BaseModel):
    id: int
    title: str
    done: bool


class TodayHabitListResponse(BaseModel):
    log_date: date
    items: list[TodayHabitItem]


class TodayHabitUpdateRequest(BaseModel):
    completed_habit_ids: list[int]
