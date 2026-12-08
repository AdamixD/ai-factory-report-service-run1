"""The report operations of `contracts/openapi.yaml`: validation and mapping only."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response, status

from app.core.problems import problem_responses
from app.core.settings import get_settings
from app.reports.schemas import ReportMetadata, ReportRequest
from app.reports.service import ReportService

router = APIRouter(prefix="/reports", tags=["reports"])
Service = Annotated[ReportService, Depends()]
ReportId = Annotated[str, Path(description="The id of the report.", json_schema_extra={"format": "uuid"})]
"""A `str`, not `uuid.UUID`: an id that is not a UUID is an unknown report, 404 (spec, edge cases)."""


def require_json(request: Request) -> None:
    """415 for a body that is not JSON, before the body is validated (research R6)."""
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "application/json" and not (
        media_type.startswith("application/") and media_type.endswith("+json")
    ):
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "The body must be application/json.")


def with_success(
    responses: dict[int | str, dict[str, Any]], code: int, success: dict[str, Any]
) -> dict[int | str, dict[str, Any]]:
    """The error responses with the success response's headers and content as the canon declares them."""
    return {**responses, code: success}


CREATED = {
    "headers": {
        "Location": {
            "description": "The path of the report's file, `/v1/reports/{id}`.",
            "required": True,
            "schema": {"type": "string", "format": "uri-reference"},
        }
    }
}
FILE = {
    "description": "The file of the report.",
    "headers": {
        "Content-Disposition": {
            "description": '`attachment; filename="<type>-<id>.<format>"`.',
            "required": True,
            "schema": {"type": "string"},
        }
    },
    "content": {
        "application/pdf": {"schema": {"type": "string", "contentMediaType": "application/pdf"}},
        "text/csv": {"schema": {"type": "string", "contentMediaType": "text/csv"}},
    },
}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_json)],
    max_body_size=get_settings().max_body_bytes,
    responses=with_success(problem_responses(400, 401, 403, 413, 415, 422, 500), 201, CREATED),
)
def createReport(request: ReportRequest, response: Response, service: Service) -> ReportMetadata:
    """Render and store a report (FR-01, FR-04..FR-07)."""
    metadata = service.create(request)
    response.headers["Location"] = f"/v1/reports/{metadata.id}"
    return metadata


@router.get(
    "/{id}",
    response_class=Response,
    responses=with_success(problem_responses(401, 403, 404), 200, FILE),
)
def getReportFile(id: ReportId, service: Service) -> Response:
    """The file of a report in the content type of its format (FR-02)."""
    file = service.file(id)
    return Response(
        content=file.content,
        media_type=file.media_type,
        headers={"Content-Disposition": f'attachment; filename="{file.filename}"'},
    )


@router.get("/{id}/metadata", responses=problem_responses(401, 403, 404))
def getReportMetadata(id: ReportId, service: Service) -> ReportMetadata:
    """The metadata of a report (FR-03)."""
    return service.metadata(id)
