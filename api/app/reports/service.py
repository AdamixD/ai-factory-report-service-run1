"""Reports: render, store and serve them to the consumer that created them (FR-01..FR-09)."""

from __future__ import annotations

import base64
import binascii
import datetime
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from http import HTTPStatus
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.core.problems import DomainError
from app.core.settings import Settings, get_settings
from app.reports import repository
from app.reports.models import Report
from app.reports.schemas import ReportFormat, ReportMetadata, ReportRequest, ReportType
from app.reports.templates import TEMPLATES

logger = logging.getLogger(__name__)
NOT_FOUND = "report-not-found"
RETENTION = datetime.timedelta(days=30)
"""BR-03: a report expires 30 days after its creation; a rule, not a setting."""


def utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC)


@dataclass(frozen=True)
class ReportFile:
    """The file of a report as the consumer downloads it (FR-02)."""

    content: bytes
    media_type: str
    filename: str


def metadata_of(report: Report) -> ReportMetadata:
    return ReportMetadata(
        id=report.id,
        type=ReportType(report.report_type),
        format=ReportFormat(report.report_format),
        template_version=report.template_version,
        created_at=report.created_at,
        expires_at=report.expires_at,
    )


class ReportService:
    def __init__(
        self,
        session: Annotated[Session, Depends(get_session)],
        settings: Annotated[Settings, Depends(get_settings)],
    ) -> None:
        self.session = session
        self.settings = settings
        self.clock: Callable[[], datetime.datetime] = utc_now

    def create(self, request: ReportRequest) -> ReportMetadata:
        """Render with the current template of the type and format, store for the retention period.

        A rendering failure stores nothing and reaches the client as a 500 problem (GR-ERR-004).
        """
        report_type = ReportType(request.type)
        template = TEMPLATES[report_type, request.format]
        try:
            content = template.render(request.data)
        except Exception:
            # The app-wide handler logs the traceback once; this entry names the report (R1-11).
            logger.error(
                "report_rendering_failed", extra={"report_type": report_type, "report_format": request.format}
            )
            raise
        created_at = self.clock()
        report = Report(
            id=uuid.uuid4(),
            consumer_id=self.settings.consumer_id,
            report_type=report_type.value,
            report_format=request.format.value,
            template_version=template.version,
            content=base64.b64encode(content).decode("ascii"),
            content_size=len(content),
            created_at=created_at,
            expires_at=created_at + RETENTION,
        )
        repository.add(self.session, report)
        self.session.commit()
        logger.info(
            "report_created",
            extra={
                "report_id": str(report.id),
                "report_type": report.report_type,
                "report_format": report.report_format,
            },
        )
        return metadata_of(report)

    def _available(self, report_id: str) -> Report:
        """The consumer's report before its expiry; anything else is the same 404 (FR-08, FR-09)."""
        try:
            key = uuid.UUID(report_id)
        except ValueError as exc:
            raise DomainError(NOT_FOUND, "No such report.", HTTPStatus.NOT_FOUND) from exc
        report = repository.find_available(self.session, key, self.settings.consumer_id, self.clock())
        if report is None:
            raise DomainError(NOT_FOUND, "No such report.", HTTPStatus.NOT_FOUND)
        return report

    def metadata(self, report_id: str) -> ReportMetadata:
        return metadata_of(self._available(report_id))

    def file(self, report_id: str) -> ReportFile:
        report = self._available(report_id)
        template = TEMPLATES[ReportType(report.report_type), ReportFormat(report.report_format)]
        try:
            content = base64.b64decode(report.content, validate=True)
        except binascii.Error:
            logger.error("report_content_corrupt", extra={"report_id": str(report.id)})
            raise
        return ReportFile(
            content=content,
            media_type=template.media_type,
            filename=f"{report.report_type}-{report.id}.{report.report_format}",
        )
