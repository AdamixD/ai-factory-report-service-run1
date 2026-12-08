"""GR-ERR-003 and GR-ERR-004: every error response is RFC 9457 Problem Details."""

from __future__ import annotations

from http import HTTPStatus

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.problems import MEDIA_TYPE, DomainError


class Probe(BaseModel):
    quantity: int


def routes(app: FastAPI) -> None:
    @app.get("/probe/missing")
    def missing() -> None:
        raise HTTPException(status_code=404, detail="No such probe.")

    @app.post("/probe/validated")
    def validated(body: Probe) -> Probe:
        return body

    @app.get("/probe/domain")
    def domain() -> None:
        raise DomainError("probe-duplicate", "A probe with this name exists.")

    @app.get("/probe/crash")
    def crash() -> None:
        raise RuntimeError("database password is hunter2")


def problem_violations(content_type: str, body: object, status: int) -> list[str]:
    """What makes an error response not RFC 9457 Problem Details (GR-ERR-003)."""
    found = []
    if content_type != MEDIA_TYPE:
        found.append(f"content type {content_type}")
    if not isinstance(body, dict):
        return [*found, "body is not an object"]
    found += [f"no {key}" for key in ("type", "title", "status") if key not in body]
    if body.get("status") not in (None, status):
        found.append("status differs from the response")
    return found


def server_error_violations(body: dict[str, object]) -> list[str]:
    """Fields a 5xx body must not carry (GR-ERR-004)."""
    return sorted(set(body) - {"type", "title", "status", "trace_id"})


def problem(response_json: dict[str, object], status: int) -> None:
    assert problem_violations(MEDIA_TYPE, response_json, status) == []
    assert response_json["title"] == HTTPStatus(status).phrase


def test_GR_ERR_003_a_response_that_is_not_a_problem_is_caught() -> None:
    assert problem_violations("application/json", {"error": "duplicate"}, 409) == [
        "content type application/json",
        "no type",
        "no title",
        "no status",
    ]
    assert (
        problem_violations(MEDIA_TYPE, {"type": "about:blank", "title": "Conflict", "status": 409}, 409) == []
    )


def test_GR_ERR_004_details_in_a_5xx_body_are_caught() -> None:
    body = {"type": "about:blank", "title": "Internal Server Error", "status": 500, "detail": "db down"}
    assert server_error_violations(body) == ["detail"]


def test_GR_ERR_003_4xx_responses_are_problem_details(app: FastAPI, client: TestClient) -> None:
    routes(app)
    for method, path, body, status in [
        ("GET", "/probe/missing", None, 404),
        ("GET", "/no/such/path", None, 404),
        ("POST", "/probe/validated", {"quantity": "many"}, 422),
        ("GET", "/probe/domain", None, 409),
    ]:
        response = client.request(method, path, json=body)
        assert response.status_code == status, path
        assert response.headers["content-type"] == MEDIA_TYPE, path
        problem(response.json(), status)


def test_GR_ERR_003_422_names_each_invalid_field_with_a_code(app: FastAPI, client: TestClient) -> None:
    routes(app)
    errors = client.post("/probe/validated", json={"quantity": "many"}).json()["errors"]
    assert errors == [{"pointer": "/quantity", "code": "int_parsing", "detail": errors[0]["detail"]}]


def test_GR_ERR_003_an_unparsable_body_is_a_400_problem(app: FastAPI, client: TestClient) -> None:
    """report-service's canon answers a body that is not well-formed JSON with 400 (spec 007, R6)."""
    routes(app)
    for content in (b"\x00\xff", b"{not json"):
        response = client.post(
            "/probe/validated", content=content, headers={"content-type": "application/json"}
        )
        assert response.status_code == 400, content
        assert response.headers["content-type"] == MEDIA_TYPE
        assert response.json()["errors"][0]["code"] == "json_invalid"


def test_GR_ERR_004_a_5xx_body_has_only_type_title_status_and_trace_id(
    app: FastAPI, client: TestClient
) -> None:
    routes(app)
    response = client.get("/probe/crash")
    assert response.status_code == 500
    assert response.headers["content-type"] == MEDIA_TYPE
    body = response.json()
    assert set(body) == {"type", "title", "status", "trace_id"}
    assert server_error_violations(body) == []
    assert "hunter2" not in response.text
