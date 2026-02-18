from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class DailyCheckinUpsertRequest(BaseModel):
    mood_score: int = Field(ge=1, le=5)
    energy_score: int = Field(ge=1, le=5)
    note: str | None = Field(default=None, max_length=500)


class DailyCheckinResponse(BaseModel):
    id: int
    checkin_date: date
    mood_score: int
    energy_score: int
    note: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DailyCheckinUpsertResponse(DailyCheckinResponse):
    created: bool
