"""The request schema takes JSON values only as the canon types them (gate 3, R1-5); no database."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from app.reports.schemas import ReportRequest
from tests.reports_sample import SHEET, request


def errors(body: dict[str, Any]) -> list[tuple[str, str]]:
    with pytest.raises(ValidationError) as caught:
        ReportRequest.model_validate(body)
    return [("/" + "/".join(str(p) for p in e["loc"]), e["type"]) for e in caught.value.errors()]


def line(**changes: Any) -> dict[str, Any]:
    phases = [{**SHEET["phases"][0], "lines": [{**SHEET["phases"][0]["lines"][0], **changes}]}]
    return request(phases=phases)


@pytest.mark.parametrize(
    ("body", "pointer", "code"),
    [
        (request(approvedAt=0), "/data/approvedAt", "datetime_type"),
        (request(approvedAt="2026-12-01"), "/data/approvedAt", "datetime_type"),
        (request(approvedAt="2026-12-01T09:00:00"), "/data/approvedAt", "datetime_type"),
        (
            request(approvedBy={"id": "0f1e2d3c4b5a49688776655443322110", "name": "Jan"}),
            "/data/approvedBy/id",
            "uuid_type",
        ),
        (request(versionNumber="1"), "/data/versionNumber", "int_type"),
        (request(versionNumber=True), "/data/versionNumber", "int_type"),
        (request(versionNumber=1.5), "/data/versionNumber", "int_from_float"),
        (line(qs="true"), "/data/phases/0/lines/0/qs", "bool_type"),
        (line(qs=1), "/data/phases/0/lines/0/qs", "bool_type"),
        (request(totalShare=100), "/data/totalShare", "decimal_string_type"),
    ],
)
def test_a_value_of_the_wrong_json_type_is_refused(body: dict[str, Any], pointer: str, code: str) -> None:
    assert (pointer, code) in errors(body)


@pytest.mark.parametrize(
    "changes",
    [
        {"versionNumber": 1.0},  # an integer in JSON Schema
        {"approvedAt": "2026-12-01T09:00:00.123+01:00"},
        {"supersededBy": {"versionNumber": 4, "approvedAt": "2026-12-05T08:00:00Z"}},
    ],
)
def test_values_the_canon_allows_are_accepted(changes: dict[str, Any]) -> None:
    ReportRequest.model_validate(request(**changes))
