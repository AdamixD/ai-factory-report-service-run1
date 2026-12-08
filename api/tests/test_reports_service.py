"""ReportService without a database: what it stores and what it refuses."""

from __future__ import annotations

import base64
import datetime
from http import HTTPStatus
from typing import Any

import pytest

from app.core.problems import DomainError
from app.core.settings import Settings
from app.reports.models import Report
from app.reports.schemas import ReportRequest
from app.reports.service import ReportService
from tests.reports_sample import request

NOW = datetime.datetime(2026, 12, 8, 12, 0, tzinfo=datetime.UTC)


class FakeSession:
    def __init__(self) -> None:
        self.added: list[Any] = []
        self.commits = 0

    def add(self, value: Any) -> None:
        self.added.append(value)

    def commit(self) -> None:
        self.commits += 1


def service(session: FakeSession) -> ReportService:
    value = ReportService(session, Settings())  # type: ignore[arg-type]
    value.clock = lambda: NOW
    return value


def test_create_stores_the_csv_for_local_dev_for_30_days() -> None:
    session = FakeSession()
    metadata = service(session).create(ReportRequest.model_validate(request("csv")))
    [report] = session.added
    assert isinstance(report, Report)
    assert session.commits == 1
    assert report.consumer_id == "local-dev"
    assert report.template_version == metadata.template_version == "1.0.0"
    assert report.created_at == metadata.created_at == NOW
    assert report.expires_at == NOW + datetime.timedelta(days=30)
    content = base64.b64decode(report.content)
    assert report.content_size == len(content) > 0
    assert content.startswith(b"formula_number,")


def test_a_failed_rendering_stores_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.reports import templates

    def broken(_: object) -> bytes:
        raise RuntimeError("renderer down")

    key = next(iter(templates.TEMPLATES))
    monkeypatch.setitem(templates.TEMPLATES, key, templates.Template("1.0.0", "x/y", broken))
    session = FakeSession()
    with pytest.raises(RuntimeError):
        service(session).create(ReportRequest.model_validate(request(key[1].value)))
    assert session.added == []
    assert session.commits == 0


@pytest.mark.parametrize("report_id", ["not-a-uuid", "", "123"])
def test_an_id_that_is_not_a_uuid_is_an_unknown_report(report_id: str) -> None:
    with pytest.raises(DomainError) as caught:
        service(FakeSession()).metadata(report_id)
    assert caught.value.code == "report-not-found"
    assert caught.value.status == HTTPStatus.NOT_FOUND
