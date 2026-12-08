"""The roles of FR-10 in the canon and the principal in front of every operation (AC US3/1, R1-3).

Gate 1 allowlists the security of the three operations until US-05 (contract-allowlist.yaml), so
the roles are checked here against the canon, and the application is checked to refuse every
operation without a principal (auth.py of core answers 401 until OIDC arrives).
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from tests.reports_sample import request

CANON = yaml.safe_load(
    (Path(__file__).resolve().parents[2] / "contracts" / "openapi.yaml").read_text("utf-8")
)
ROLES = {
    ("/v1/reports", "post"): ["Report.Writer"],
    ("/v1/reports/{id}", "get"): ["Report.Reader"],
    ("/v1/reports/{id}/metadata", "get"): ["Report.Reader"],
}


@pytest.mark.parametrize(("path", "method"), ROLES)
def test_the_canon_names_the_role_of_each_operation(path: str, method: str) -> None:
    operation = CANON["paths"][path][method]
    assert operation["security"] == [{"oauth2": ROLES[path, method]}]
    assert "FR-10" in operation["x-fr"]


def test_the_roles_are_the_scopes_of_the_client_credentials_scheme() -> None:
    flows = CANON["components"]["securitySchemes"]["oauth2"]["flows"]
    assert set(flows["clientCredentials"]["scopes"]) == {"Report.Writer", "Report.Reader"}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/v1/reports"),
        ("get", "/v1/reports/0f1e2d3c-4b5a-4968-8776-655443322110"),
        ("get", "/v1/reports/x/metadata"),
    ],
)
def test_no_operation_answers_without_a_principal(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json=request() if method == "post" else None)
    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
