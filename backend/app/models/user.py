from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, Date, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db import Base

if TYPE_CHECKING:
    from backend.app.models.assistant_message import AssistantMessage
    from backend.app.models.daily_checkin import DailyCheckin
    from backend.app.models.habit import Habit
    from backend.app.models.user_profile import UserProfile


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    language_code: Mapped[str | None] = mapped_column(String(16), nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Europe/Moscow")
    reminders_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    checkin_reminder_hour: Mapped[int] = mapped_column(Integer, default=20)
    last_checkin_reminder_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    weekly_summary_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    weekly_summary_hour: Mapped[int] = mapped_column(Integer, default=21)
    weekly_summary_weekday: Mapped[int] = mapped_column(Integer, default=6)
    last_weekly_summary_week_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    habits: Mapped[list["Habit"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    daily_checkins: Mapped[list["DailyCheckin"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    assistant_messages: Mapped[list["AssistantMessage"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="AssistantMessage.created_at",
    )
    profile: Mapped["UserProfile | None"] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
