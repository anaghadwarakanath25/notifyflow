from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from notify_flow.api.health import router as health_router
from notify_flow.api.middleware import request_context_middleware
from notify_flow.core.config import get_settings
from notify_flow.core.errors import register_exception_handlers
from notify_flow.core.logging import configure_logging
from notify_flow.db.session import create_engine, create_sessionmaker


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = create_engine(get_settings().database_url)
    settings = get_settings()
    app.state.redis = Redis.from_url(settings.redis_url)
    app.state.engine = engine
    app.state.sessionmaker = create_sessionmaker(engine)
    app.state.redis = Redis.from_url(settings.redis_url)
    yield
    await app.state.redis.aclose()
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
    app.include_router(health_router)
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)
    app.middleware("http")(request_context_middleware)
    register_exception_handlers(app)
    return app


app = create_app()
