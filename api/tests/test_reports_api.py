"""The report operations end to end on PostgreSQL (FR-01..FR-09, NFR-02, NFR-03)."""

from __future__ import annotations

import base64
import datetime
import io
import json
import logging
import uuid
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.auth import Principal, current_principal
from app.core.db import get_session
from app.core.logging import JsonFormatter
from tests.reports_sample import request

pytestmark = pytest.mark.db
PROBLEM = "application/problem+json"
TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"


@pytest.fixture
def api(db_engine: Engine) -> Iterator[TestClient]:
    from app.main import create_app

    factory = sessionmaker(bind=db_engine, expire_on_commit=False)

    def session() -> Iterator[Session]:
        with factory() as value:
            yield value

    application: FastAPI = create_app()
    application.dependency_overrides[get_session] = session
    application.dependency_overrides[current_principal] = lambda: Principal(subject="test")
    with TestClient(application, raise_server_exceptions=False) as client:
        yield client


def store(engine: Engine, consumer: str, created_at: datetime.datetime) -> uuid.UUID:
    report_id = uuid.uuid4()
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO report VALUES (:id, :consumer, 'formula-sheet', 'csv', '1.0.0', :content, 3, "
                ":created, :expires)"
            ),
            {
                "id": report_id,
                "consumer": consumer,
                "content": base64.b64encode(b"a,b").decode(),
                "created": created_at,
                "expires": created_at + datetime.timedelta(days=30),
            },
        )
    return report_id


@pytest.mark.parametrize(
    ("report_format", "media_type", "magic"),
    [("pdf", "application/pdf", b"%PDF-"), ("csv", "text/csv", b"formula_number,")],
)
def test_a_report_is_created_and_served(
    api: TestClient, report_format: str, media_type: str, magic: bytes
) -> None:
    created = api.post("/v1/reports", json=request(report_format))
    assert created.status_code == 201, created.text
    metadata = created.json()
    assert set(metadata) == {"id", "type", "format", "templateVersion", "createdAt", "expiresAt"}
    assert metadata["format"] == report_format
    assert metadata["templateVersion"] == "1.0.0"
    created_at = datetime.datetime.fromisoformat(metadata["createdAt"])
    assert datetime.datetime.fromisoformat(metadata["expiresAt"]) - created_at == datetime.timedelta(days=30)
    assert created.headers["location"] == f"/v1/reports/{metadata['id']}"

    file = api.get(created.headers["location"])
    assert file.status_code == 200
    assert file.headers["content-type"].split(";")[0] == media_type
    assert file.headers["content-disposition"] == (
        f'attachment; filename="formula-sheet-{metadata["id"]}.{report_format}"'
    )
    assert file.content.startswith(magic)
    assert api.get(f"{created.headers['location']}/metadata").json() == metadata


@pytest.mark.parametrize(
    ("body", "pointer", "code"),
    [
        ({**request(), "format": "xlsx"}, "/format", "report-format-not-supported"),
        ({**request(), "type": "bom"}, "/type", "report-type-not-supported"),
        (request(totalShare="12.3456"), "/data/totalShare", "decimal_string_pattern"),
        (request(totalShare=12.5), "/data/totalShare", "decimal_string_type"),
    ],
)
def test_invalid_data_is_a_422_naming_the_field(
    api: TestClient, body: object, pointer: str, code: str
) -> None:
    response = api.post("/v1/reports", json=body)
    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM
    assert {"pointer": pointer, "code": code} in [
        {"pointer": e["pointer"], "code": e["code"]} for e in response.json()["errors"]
    ]


def test_malformed_json_is_a_400(api: TestClient) -> None:
    response = api.post("/v1/reports", content=b'{"type":', headers={"content-type": "application/json"})
    assert response.status_code == 400
    assert response.headers["content-type"] == PROBLEM


def test_a_json_media_type_with_a_suffix_is_accepted(api: TestClient) -> None:
    body = json.dumps(request("csv")).encode()
    response = api.post("/v1/reports", content=body, headers={"content-type": "application/vnd.report+json"})
    assert response.status_code == 201


def test_a_body_that_is_not_json_is_a_415(api: TestClient) -> None:
    response = api.post("/v1/reports", content=b"type=formula-sheet", headers={"content-type": "text/plain"})
    assert response.status_code == 415
    assert response.headers["content-type"] == PROBLEM


def test_a_body_over_1_mb_is_a_413_before_rendering(api: TestClient) -> None:
    body = json.dumps(request(formulaName="x" * 1_100_000)).encode()
    declared = api.post("/v1/reports", content=body, headers={"content-type": "application/json"})
    streamed = api.post(
        "/v1/reports",
        content=iter([body[:600_000], body[600_000:]]),
        headers={"content-type": "application/json"},
    )
    for response in (declared, streamed):
        assert response.status_code == 413
        assert response.headers["content-type"] == PROBLEM


def test_unknown_foreign_expired_and_malformed_ids_are_404(api: TestClient, db_engine: Engine) -> None:
    now = datetime.datetime.now(datetime.UTC)
    foreign = store(db_engine, "other-consumer", now)
    expired = store(db_engine, "local-dev", now - datetime.timedelta(days=30, seconds=1))
    live = store(db_engine, "local-dev", now - datetime.timedelta(days=29))
    for report_id in (uuid.uuid4(), foreign, expired, "not-a-uuid"):
        for suffix in ("", "/metadata"):
            response = api.get(f"/v1/reports/{report_id}{suffix}")
            assert response.status_code == 404, (report_id, suffix)
            assert response.headers["content-type"] == PROBLEM
            assert response.json()["code"] == "report-not-found"
    assert api.get(f"/v1/reports/{live}").content == b"a,b"


def test_every_log_line_of_a_request_carries_its_trace_id(api: TestClient) -> None:
    buffer = io.StringIO()
    handler = logging.StreamHandler(buffer)
    handler.setFormatter(JsonFormatter("api"))
    logging.getLogger().addHandler(handler)
    try:
        response = api.post(
            "/v1/reports", json=request("csv"), headers={"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"}
        )
    finally:
        logging.getLogger().removeHandler(handler)
    assert response.status_code == 201
    lines = [json.loads(line) for line in buffer.getvalue().splitlines() if line.startswith("{")]
    assert [line["event"] for line in lines if line["event"] == "report_created"]
    assert {line["trace_id"] for line in lines} == {TRACE}
