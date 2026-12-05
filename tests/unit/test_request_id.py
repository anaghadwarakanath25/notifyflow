from fastapi.testclient import TestClient

from notify_flow.main import create_app


def test_generates_request_id() -> None:
    res = TestClient(create_app()).get("/health")
    assert len(res.headers["X-Request-ID"]) == 32


def test_echoes_valid_request_id() -> None:
    res = TestClient(create_app()).get("/health", headers={"X-Request-ID": "abc-123"})
    assert res.headers["X-Request-ID"] == "abc-123"


def test_replaces_unsafe_request_id() -> None:
    res = TestClient(create_app()).get("/health", headers={"X-Request-ID": "bad id!\t"})
    assert res.headers["X-Request-ID"] != "bad id!\t"
    assert len(res.headers["X-Request-ID"]) == 32
