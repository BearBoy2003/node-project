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


class WeeklyHabitProgress(BaseModel):
    id: int
    title: str
    completed_days: int
    tracked_days: int
    completion_ratio: float


class WeeklySummaryResponse(BaseModel):
    week_start: date
    week_end: date
    tracked_days: int
    checkin_count: int
    average_mood: float | None
    average_energy: float | None
    active_habit_count: int
    completed_habit_days: int
    habit_completion_ratio: float
    habits: list[WeeklyHabitProgress]
    summary_text: str
    summary_source: str
