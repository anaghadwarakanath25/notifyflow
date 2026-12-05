import structlog
from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from sqlalchemy import text

from notify_flow.api.deps import RedisDep, SessionDep, SettingsDep

log = structlog.get_logger()
router = APIRouter(tags=["ops"])


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    version: str


@router.get("/health")
async def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        environment=settings.environment,
        version=settings.version,
    )


@router.get("/ready")
async def ready(response: Response, session: SessionDep, redis: RedisDep) -> dict[str, object]:
    checks: dict[str, str] = {}

    try:
        await session.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except Exception:
        log.exception("ready_check_failed", dependency="postgres")
        checks["postgres"] = "fail"

    try:
        await redis.ping()
        checks["redis"] = "ok"
    except Exception:
        log.exception("ready_check_failed", dependency="redis")
        checks["redis"] = "fail"

    healthy = all(v == "ok" for v in checks.values())
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ready" if healthy else "unavailable", "checks": checks}
