from fastapi.testclient import TestClient

from notify_flow.api.deps import get_redis, get_session
from notify_flow.main import create_app


class FakeSession:
    async def execute(self, *args: object, **kwargs: object) -> None:
        return None


class FakeRedis:
    async def ping(self) -> bool:
        return True


class BrokenRedis:
    async def ping(self) -> bool:
        raise ConnectionError("redis down")


async def fake_session() -> FakeSession:
    return FakeSession()


def test_ready_ok() -> None:
    app = create_app()
    app.dependency_overrides[get_session] = fake_session
    app.dependency_overrides[get_redis] = lambda: FakeRedis()
    res = TestClient(app).get("/ready")
    assert res.status_code == 200
    assert res.json() == {"status": "ready", "checks": {"postgres": "ok", "redis": "ok"}}


def test_ready_503_when_redis_down() -> None:
    app = create_app()
    app.dependency_overrides[get_session] = fake_session
    app.dependency_overrides[get_redis] = lambda: BrokenRedis()
    res = TestClient(app).get("/ready")
    assert res.status_code == 503
    assert res.json()["checks"] == {"postgres": "ok", "redis": "fail"}
