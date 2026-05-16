import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from streaming_support.api.routes.agent import router as agent_router
from streaming_support.api.routes.health import router as health_router
from streaming_support.db.session import get_engine


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    logging.basicConfig(level=logging.INFO)
    from streaming_support.orchestration.service import ensure_otel_configured

    ensure_otel_configured()
    yield
    eng = get_engine()
    await eng.dispose()
    get_engine.cache_clear()
    from streaming_support.config import get_settings

    get_settings.cache_clear()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Streaming support assistant",
        version="0.1.0",
        description="Multi-agent streaming and rental support API backed by Pagila.",
        lifespan=lifespan,
    )
    app.include_router(health_router)
    app.include_router(agent_router)
    return app
