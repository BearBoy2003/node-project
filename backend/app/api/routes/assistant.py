from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.api.common import get_user_by_telegram_id
from backend.app.db import get_db_session
from backend.app.schemas.assistant import AssistantMessageRequest, AssistantMessageResponse
from backend.app.services.assistant import build_assistant_response

router = APIRouter(tags=["assistant"])


@router.post("/users/{telegram_id}/assistant/messages", response_model=AssistantMessageResponse)
async def post_assistant_message(
    telegram_id: int,
    payload: AssistantMessageRequest,
    session: AsyncSession = Depends(get_db_session),
) -> AssistantMessageResponse:
    user = await get_user_by_telegram_id(telegram_id, session)
    normalized_text = " ".join(payload.text.split()).strip()
    reply_text, source = await build_assistant_response(
        session,
        user,
        text=normalized_text,
    )
    return AssistantMessageResponse(reply_text=reply_text, source=source)
