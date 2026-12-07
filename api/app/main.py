"""Application factory: `uvicorn app.main:app` (development: `--reload --port 8000`)."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.routing import APIRoute

from app.core import problems
from app.core.logging import configure_logging, trace_id_from, trace_id_var
from app.core.settings import get_settings
from app.routes import v1

logger = logging.getLogger(__name__)


def operation_id(route: APIRoute) -> str:
    """`operationId` is the endpoint function's name, as in the canon (ADR-0050)."""
    return route.name


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.service_name, settings.log_level)
    app = FastAPI(
        title=settings.service_name,
        separate_input_output_schemas=False,
        generate_unique_id_function=operation_id,
    )
    problems.install(app)

    @app.middleware("http")
    async def trace(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        token = trace_id_var.set(trace_id_from(request.headers.get("traceparent")))
        try:
            return await call_next(request)
        except Exception:
            # Inside the trace, so the log entry and the 500 problem carry the trace_id (GR-ERR-004).
            logger.exception("unhandled_error")
            return problems.problem(500)
        finally:
            trace_id_var.reset(token)

    @app.get("/health", include_in_schema=False)
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(v1)
    build_openapi = app.openapi

    def openapi() -> dict[str, Any]:
        """The exported schema with the `Problem` components the error responses refer to."""
        if app.openapi_schema is None:
            schema = build_openapi()
            schema.setdefault("components", {}).setdefault("schemas", {}).update(problems.problem_schemas())
            app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]
    return app


app = create_app()
