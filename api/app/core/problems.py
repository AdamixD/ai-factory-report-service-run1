"""RFC 9457 Problem Details for every error response (GR-ERR-003, GR-ERR-004).

Every error is `application/problem+json` with `type`, `title` and `status`. A 422 adds
`errors[]` (one entry per invalid field, with a stable `code`); a 5xx carries only `type`,
`title`, `status` and `trace_id`, and the details go to the log.
"""

from __future__ import annotations

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import DBAPIError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.db import sqlstate
from app.core.logging import trace_id_var

MEDIA_TYPE = "application/problem+json"
logger = logging.getLogger(__name__)


class ProblemError(BaseModel):
    """One invalid field of a 422 problem."""

    model_config = ConfigDict(title="ProblemError")
    pointer: str
    code: str
    detail: str


class Problem(BaseModel):
    """RFC 9457 Problem Details as every error response carries it (the canon's `Problem`)."""

    model_config = ConfigDict(title="Problem")
    type: str
    title: str
    status: int
    detail: str | None = None
    code: str | None = None
    errors: list[ProblemError] | None = None
    trace_id: str | None = None


def problem_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """`responses=` of a route: each status as `application/problem+json` with `Problem` (ADR-0050).

    Declare every error status the canon lists for the operation, 422 included, so the
    exported schema matches the canon: `@router.get(..., responses=problem_responses(404, 422))`.
    """
    return {
        status: {
            "description": HTTPStatus(status).phrase,
            "content": {MEDIA_TYPE: {"schema": {"$ref": "#/components/schemas/Problem"}}},
        }
        for status in statuses
    }


class DomainError(Exception):
    """A rule of the domain refused the request; maps to a 4xx problem with a stable code."""

    status = HTTPStatus.CONFLICT

    def __init__(self, code: str, detail: str, status: HTTPStatus | None = None) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail
        if status is not None:
            self.status = status


def problem(status: int, *, detail: str | None = None, **extra: object) -> JSONResponse:
    phrase = HTTPStatus(status).phrase
    body: dict[str, Any] = {"type": "about:blank", "title": phrase, "status": status}
    if status >= 500:
        body["trace_id"] = trace_id_var.get()
    else:
        if detail is not None:
            body["detail"] = detail
        body.update(extra)
    return JSONResponse(body, status_code=status, media_type=MEDIA_TYPE)


# FastAPI answers a body it cannot decode (not UTF-8) with this 400. report-service's canon
# declares 400 for a body that is not well-formed JSON, so it stays a 400 problem, like a JSON
# syntax error (spec 007, research R6).
UNPARSABLE_BODY = "There was an error parsing the body"
MALFORMED = {"pointer": "", "code": "json_invalid", "detail": "The body is not valid JSON."}


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == HTTPStatus.BAD_REQUEST and exc.detail == UNPARSABLE_BODY:
        return problem(400, detail="The body is not valid JSON.", errors=[MALFORMED])
    detail = exc.detail if isinstance(exc.detail, str) else None
    response = problem(exc.status_code, detail=detail)
    for name, value in (exc.headers or {}).items():
        response.headers[name] = value
    return response


async def _validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    if any(error["type"] == "json_invalid" for error in exc.errors()):
        return problem(400, detail="The body is not valid JSON.", errors=[MALFORMED])
    errors = [
        {
            "pointer": "/" + "/".join(str(part) for part in error["loc"][1:]),
            "code": error["type"],
            "detail": error["msg"],
        }
        for error in exc.errors()
    ]
    return problem(422, detail="The request is not valid.", errors=errors)


async def _domain_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    return problem(int(exc.status), detail=exc.detail, code=exc.code)


# PostgreSQL refuses a NUL character in text (SQLSTATE 22021, "invalid byte sequence"): the
# request carried it, so it is an invalid request, not a server error (found by gate 3).
INVALID_TEXT = "22021"


async def _data_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DBAPIError)
    if sqlstate(exc) == INVALID_TEXT:
        errors = [{"pointer": "", "code": "text_invalid", "detail": "Text must not contain a NUL character."}]
        return problem(422, detail="The request is not valid.", errors=errors)
    logger.error("unhandled_error", exc_info=exc)
    return problem(500)


async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
    logger.error("unhandled_error", exc_info=exc)
    return problem(500)


def problem_schemas() -> dict[str, Any]:
    """`Problem` and `ProblemError` as components of the exported schema (`create_app`)."""
    schema = Problem.model_json_schema(ref_template="#/components/schemas/{model}")
    nested: dict[str, Any] = schema.pop("$defs", {})
    return {**nested, "Problem": schema}


def install(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(DomainError, _domain_error)
    app.add_exception_handler(DBAPIError, _data_error)
    app.add_exception_handler(Exception, _unexpected)
