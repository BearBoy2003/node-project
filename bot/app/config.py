from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str = ""
    backend_base_url: str = "http://localhost:8000"
    backend_api_secret: str = ""
    backend_request_timeout: int = 10
    transcription_request_timeout: int = 35
    polling_timeout: int = 30
    reminder_poll_interval: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
