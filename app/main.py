from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.v1.work_items import router as work_items_router
from app.core.error_handlers import register_exception_handlers
from app.routers.websocket_router import router as websocket_router
from app.routers.websocket_events_router import router as websocket_events_router

def create_app(
    async_session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> FastAPI:
    application = FastAPI()
    if async_session_factory is not None:
        application.state.async_session_factory = async_session_factory
    register_exception_handlers(application)
    application.include_router(work_items_router, prefix="/api/v1")
    application.include_router(websocket_router)
    application.include_router(websocket_events_router)
    return application

app = create_app()