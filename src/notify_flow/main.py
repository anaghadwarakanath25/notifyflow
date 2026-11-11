from fastapi import FastAPI

from notify_flow.api import health


def create_app() -> FastAPI:
    app = FastAPI(title="notify_flow")
    app.include_router(health.router)
    return app


app = create_app()
