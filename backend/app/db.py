from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from backend.app.config import get_settings


class Base(DeclarativeBase):
    pass


settings = get_settings()


def ensure_sqlite_directory(database_url: str) -> None:
    sqlite_prefixes = ("sqlite+aiosqlite:///", "sqlite:///")
    if not database_url.startswith(sqlite_prefixes):
        return

    for prefix in sqlite_prefixes:
        if database_url.startswith(prefix):
            db_path = Path(database_url.removeprefix(prefix))
            break
    else:
        return

    db_path.parent.mkdir(parents=True, exist_ok=True)


ensure_sqlite_directory(settings.database_url)
engine = create_async_engine(settings.database_url, future=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    from backend.app.models.assistant_message import AssistantMessage
    from backend.app.models.daily_checkin import DailyCheckin
    from backend.app.models.habit import Habit
    from backend.app.models.habit_log import HabitLog
    from backend.app.models.user import User
    from backend.app.models.user_profile import UserProfile

    _ = (User, Habit, HabitLog, DailyCheckin, UserProfile, AssistantMessage)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
