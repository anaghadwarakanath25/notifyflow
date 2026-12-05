from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

from notify_flow.core.errors import ConflictError, NotFoundError
from notify_flow.main import create_app


class Body(BaseModel):
    name: str
    count: int


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app()

    @app.get("/_t/not-found")
    async def not_found() -> None:
        raise NotFoundError("tenant 42 missing")

    @app.get("/_t/conflict")
    async def conflict() -> None:
        raise ConflictError()

    @app.post("/_t/body")
    async def body(payload: Body) -> Body:
        return payload

    @app.get("/_t/boom")
    async def boom() -> None:
        raise RuntimeError("secret internal detail")

    # raise_server_exceptions=False: let the 500 handler answer, not the test client.
    yield TestClient(app, raise_server_exceptions=False)


def _is_problem(response_content_type: str) -> bool:
    return response_content_type.startswith("application/problem+json")


def test_app_error_is_problem_json(client: TestClient) -> None:
    r = client.get("/_t/not-found")
    assert r.status_code == 404
    assert _is_problem(r.headers["content-type"])
    data = r.json()
    assert data["title"] == "Not Found"
    assert data["detail"] == "tenant 42 missing"
    assert data["type"] == "urn:notify_flow:problem:not-found"
    assert data["instance"] == "/_t/not-found"


def test_conflict_uses_default_detail(client: TestClient) -> None:
    r = client.get("/_t/conflict")
    assert r.status_code == 409
    assert r.json()["detail"] == "Conflict"


def test_unknown_route_is_problem_json(client: TestClient) -> None:
    r = client.get("/_t/does-not-exist")
    assert r.status_code == 404
    assert _is_problem(r.headers["content-type"])
    assert r.json()["title"] == "Not Found"


def test_validation_error_has_errors_and_no_input(client: TestClient) -> None:
    r = client.post("/_t/body", json={"name": "x", "count": "not-an-int"})
    assert r.status_code == 422
    assert _is_problem(r.headers["content-type"])
    errors = r.json()["errors"]
    assert errors[0]["loc"] == ["body", "count"]
    assert all("input" not in e for e in errors)


def test_unhandled_error_hides_internals(client: TestClient) -> None:
    r = client.get("/_t/boom")
    assert r.status_code == 500
    assert _is_problem(r.headers["content-type"])
    assert "secret" not in r.text
    assert r.json()["detail"] == "An unexpected error occurred."
