from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="NOTIFY_", extra="ignore")

    app_name: str = "notify_flow"
    version: str = "0.1.0"
    environment: str = "local"
    database_url: str = "postgresql+asyncpg://notify:notify@localhost:5432/notify"
    redis_url: str = "redis://localhost:6379/0"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    log_level: str = "INFO"
    log_json: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
