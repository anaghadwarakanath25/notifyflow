from fastapi import APIRouter
from pydantic import BaseModel

from notify_flow.api.deps import SettingsDep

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
