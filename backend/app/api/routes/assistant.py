from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import get_user_by_telegram_id
from backend.app.db import get_db_session
from backend.app.schemas.assistant import (
    AssistantMessageRequest,
    AssistantMessageResponse,
    AssistantProfileResponse,
    AssistantProfileUpdateRequest,
)
from backend.app.services.assistant import (
    build_assistant_response,
    get_user_profile,
    save_assistant_exchange,
    update_user_profile_fields,
    update_user_profile_from_text,
)

router = APIRouter(tags=["assistant"])


@router.post("/users/{telegram_id}/assistant/messages", response_model=AssistantMessageResponse)
async def post_assistant_message(
    telegram_id: int,
    payload: AssistantMessageRequest,
    session: AsyncSession = Depends(get_db_session),
) -> AssistantMessageResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    normalized_text = " ".join(payload.text.split()).strip()
    await update_user_profile_from_text(session, user, normalized_text)
    reply_text, source = await build_assistant_response(
        session,
        user,
        text=normalized_text,
    )
    await save_assistant_exchange(
        session,
        user_id=user.id,
        user_text=normalized_text,
        assistant_text=reply_text,
    )
    await session.commit()
    return AssistantMessageResponse(reply_text=reply_text, source=source)


@router.put("/users/{telegram_id}/assistant/profile", response_model=AssistantProfileResponse)
async def put_assistant_profile(
    telegram_id: int,
    payload: AssistantProfileUpdateRequest,
    session: AsyncSession = Depends(get_db_session),
) -> AssistantProfileResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    await update_user_profile_fields(
        session,
        user,
        preferred_name=payload.preferred_name,
        age=payload.age,
        city=payload.city,
        occupation=payload.occupation,
    )
    await session.commit()

    profile = await get_user_profile(session, user.id)
    if profile is None:
        return AssistantProfileResponse()

    return AssistantProfileResponse(
        preferred_name=profile.preferred_name,
        age=profile.age,
        city=profile.city,
        occupation=profile.occupation,
    )


@router.get("/users/{telegram_id}/assistant/profile", response_model=AssistantProfileResponse)
async def get_assistant_profile(
    telegram_id: int,
    session: AsyncSession = Depends(get_db_session),
) -> AssistantProfileResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    profile = await get_user_profile(session, user.id)
    if profile is None:
        return AssistantProfileResponse()

    return AssistantProfileResponse(
        preferred_name=profile.preferred_name,
        age=profile.age,
        city=profile.city,
        occupation=profile.occupation,
    )
