from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from backend.app.api.common import verify_backend_request
from backend.app.api.routes.assistant import router as assistant_router
from backend.app.api.routes.checkins import router as checkins_router
from backend.app.api.routes.habit_logs import router as habit_logs_router
from backend.app.api.routes.habits import router as habits_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.reminders import router as reminders_router
from backend.app.api.routes.replies import router as replies_router
from backend.app.api.routes.summary import router as summary_router
from backend.app.api.routes.transcriptions import router as transcriptions_router
from backend.app.api.routes.users import router as users_router
from backend.app.db import init_db
from shared.constants import APP_NAME


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    yield


app = FastAPI(title=f"{APP_NAME} Backend", lifespan=lifespan)


@app.middleware("http")
async def backend_auth_middleware(request: Request, call_next):
    if request.url.path != "/api/v1/health":
        verify_backend_request(request)
    return await call_next(request)


app.include_router(health_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(habits_router, prefix="/api/v1")
app.include_router(habit_logs_router, prefix="/api/v1")
app.include_router(checkins_router, prefix="/api/v1")
app.include_router(assistant_router, prefix="/api/v1")
app.include_router(summary_router, prefix="/api/v1")
app.include_router(replies_router, prefix="/api/v1")
app.include_router(transcriptions_router, prefix="/api/v1")
app.include_router(reminders_router, prefix="/api/v1")
