from fastapi.testclient import TestClient

from notify_flow.core.config import Settings, get_settings
from notify_flow.main import create_app


def test_health_ok() -> None:
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_uses_overridden_settings() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        app_name="test-app", environment="test"
    )
    client = TestClient(app)
    body = client.get("/health").json()
    assert body["app"] == "test-app"
    assert body["environment"] == "test"


def test_health_rejects_wrong_method() -> None:
    client = TestClient(create_app())
    assert client.post("/health").status_code == 405
