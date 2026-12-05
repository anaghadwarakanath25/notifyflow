from http import HTTPStatus
from typing import Any, cast

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_JSON = "application/problem+json"
TYPE_PREFIX = "urn:notify_flow:problem:"

logger = structlog.get_logger()


class AppError(Exception):
    """Base for expected domain/API errors. Subclass per failure kind."""

    status_code: int = 400
    title: str = "Bad Request"
    slug: str = "bad-request"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.title
        super().__init__(self.detail)


class NotFoundError(AppError):
    status_code = 404
    title = "Not Found"
    slug = "not-found"


class ConflictError(AppError):
    status_code = 409
    title = "Conflict"
    slug = "conflict"


def _problem(
    request: Request,
    *,
    status: int,
    title: str,
    slug: str,
    detail: str,
    headers: dict[str, str] | None = None,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"{TYPE_PREFIX}{slug}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
    }
    request_id = structlog.contextvars.get_contextvars().get("request_id")
    if request_id:
        body["request_id"] = request_id
    if extra:
        body.update(extra)
    return JSONResponse(body, status_code=status, headers=headers, media_type=PROBLEM_JSON)


async def _app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    err = cast(AppError, exc)
    return _problem(
        request,
        status=err.status_code,
        title=err.title,
        slug=err.slug,
        detail=err.detail,
    )


async def _http_error_handler(request: Request, exc: Exception) -> JSONResponse:
    err = cast(StarletteHTTPException, exc)
    phrase = HTTPStatus(err.status_code).phrase
    return _problem(
        request,
        status=err.status_code,
        title=phrase,
        slug=phrase.lower().replace(" ", "-"),
        detail=str(err.detail),
        headers=dict(err.headers) if err.headers else None,
    )


async def _validation_error_handler(request: Request, exc: Exception) -> JSONResponse:
    err = cast(RequestValidationError, exc)
    # Strip "input" and "ctx": they can echo user data or hold non-JSON objects.
    errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in err.errors()]
    return _problem(
        request,
        status=422,
        title="Validation Error",
        slug="validation-error",
        detail="Request validation failed.",
        extra={"errors": errors},
    )


async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_error", path=request.url.path)
    return _problem(
        request,
        status=500,
        title="Internal Server Error",
        slug="internal-error",
        detail="An unexpected error occurred.",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(Exception, _unhandled_error_handler)
