from fastapi import APIRouter

from backend.app.config import get_settings
from shared.constants import APP_NAME

router = APIRouter(tags=["health"])


@router.get("/health")
async def healthcheck() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "backend",
        "app": APP_NAME,
        "environment": settings.app_env,
    }

