from pydantic import BaseModel, Field


class ReminderSettingsResponse(BaseModel):
    reminders_enabled: bool
    checkin_reminder_hour: int
    weekly_summary_enabled: bool
    weekly_summary_hour: int
    weekly_summary_weekday: int


class ReminderSettingsUpdate(BaseModel):
    reminders_enabled: bool | None = None
    checkin_reminder_hour: int | None = Field(default=None, ge=0, le=23)
    weekly_summary_enabled: bool | None = None
    weekly_summary_hour: int | None = Field(default=None, ge=0, le=23)
    weekly_summary_weekday: int | None = Field(default=None, ge=0, le=6)


class DueCheckinReminderUser(BaseModel):
    telegram_id: int
    timezone: str
    first_name: str | None = None
    checkin_reminder_hour: int


class MarkReminderSentResponse(BaseModel):
    ok: bool = True


class DueWeeklySummaryUser(BaseModel):
    telegram_id: int
    timezone: str
    first_name: str | None = None
    weekly_summary_hour: int
    weekly_summary_weekday: int


class MarkWeeklySummarySentResponse(BaseModel):
    ok: bool = True
