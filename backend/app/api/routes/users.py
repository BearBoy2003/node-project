from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db import get_db_session
from backend.app.models.user import User
from backend.app.schemas.users import UserResponse, UserUpsertRequest

router = APIRouter(tags=["users"])


@router.post("/users/upsert", response_model=UserResponse)
async def upsert_user(
    payload: UserUpsertRequest,
    session: AsyncSession = Depends(get_db_session),
) -> User:
    result = await session.execute(select(User).where(User.telegram_id == payload.telegram_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(telegram_id=payload.telegram_id)
        session.add(user)

    user.username = payload.username
    user.first_name = payload.first_name
    user.last_name = payload.last_name
    user.language_code = payload.language_code
    user.timezone = payload.timezone

    await session.commit()
    await session.refresh(user)
    return user

