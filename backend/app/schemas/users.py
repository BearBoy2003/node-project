from pydantic import BaseModel, ConfigDict


class UserUpsertRequest(BaseModel):
    telegram_id: int
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    language_code: str | None = None
    timezone: str = "Europe/Moscow"


class UserResponse(BaseModel):
    id: int
    telegram_id: int
    username: str | None
    first_name: str | None
    last_name: str | None
    language_code: str | None
    timezone: str

    model_config = ConfigDict(from_attributes=True)

