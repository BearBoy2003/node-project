from pydantic import BaseModel, Field


class HabitReplaceRequest(BaseModel):
    habits: list[str] = Field(min_length=1, max_length=10)


class HabitResponse(BaseModel):
    id: int
    title: str
    is_active: bool


class HabitListResponse(BaseModel):
    items: list[HabitResponse]
