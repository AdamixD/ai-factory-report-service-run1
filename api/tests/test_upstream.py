"""The upstream factory (ADR-0049) against a fake upstream on httpx2.MockTransport."""

from __future__ import annotations

import base64
import io
import json
import logging
from collections.abc import Iterator
from pathlib import Path

import httpx2
import pytest

from app.core import upstream
from app.core.logging import JsonFormatter, trace_id_var
from app.core.settings import get_settings

LIST = """\
schema: 1
upstreams:
  - name: catalog
    base-url-env: CATALOG_URL
    mode: basic
    in-idp: false
    secrets: {username: CATALOG_USER, password: CATALOG_PASSWORD}
  - name: rates
    base-url-env: RATES_URL
    mode: api-key
    in-idp: false
    header: X-Api-Key
    secrets: {api-key: RATES_KEY}
    timeout-seconds: 3
  - name: legacy
    base-url-env: LEGACY_URL
    mode: api-key
    in-idp: false
    header: key
    in: query
    reason: the vendor accepts the key only as a query parameter
    secrets: {api-key: LEGACY_KEY}
  - name: billing
    base-url-env: BILLING_URL
    mode: oidc-client-credentials
    in-idp: true
"""


@pytest.fixture(autouse=True)
def configured(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    path = tmp_path / "upstreams.yaml"
    path.write_text(LIST, encoding="utf-8")
    for name, value in {
        "UPSTREAMS_FILE": str(path),
        "CATALOG_URL": "https://catalog.example.com",
        "CATALOG_USER": "svc",
        "CATALOG_PASSWORD": "basic-s3cr3t",
        "RATES_URL": "https://rates.example.com",
        "RATES_KEY": "key-s3cr3t",
        "LEGACY_URL": "https://legacy.example.com",
        "LEGACY_KEY": "legacy-s3cr3t",
        "BILLING_URL": "https://billing.example.com",
    }.items():
        monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    upstream.upstreams.cache_clear()
    yield
    get_settings.cache_clear()
    upstream.upstreams.cache_clear()


def fake(seen: list[httpx2.Request]) -> httpx2.MockTransport:
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"ok": True})

    return httpx2.MockTransport(handler)


def logged(action: object) -> str:
    buffer = io.StringIO()
    handler = logging.StreamHandler(buffer)
    handler.setFormatter(JsonFormatter("api"))
    logging.getLogger().addHandler(handler)
    previous = logging.getLogger().level
    logging.getLogger().setLevel(logging.INFO)
    try:
        assert callable(action)
        action()
    finally:
        logging.getLogger().removeHandler(handler)
        logging.getLogger().setLevel(previous)
    return buffer.getvalue()


def test_basic_sends_the_header_and_never_logs_the_secret() -> None:
    seen: list[httpx2.Request] = []
    with upstream.client("catalog", transport=fake(seen)) as client:
        output = logged(lambda: client.get("/products"))
    expected = base64.b64encode(b"svc:basic-s3cr3t").decode()
    assert seen[0].headers["authorization"] == f"Basic {expected}"
    assert "basic-s3cr3t" not in output
    assert expected not in output
    entry = json.loads(output.splitlines()[-1])
    assert entry["event"] == "upstream_called"
    assert entry["upstream"] == "catalog"
    assert entry["status"] == 200


def test_api_key_in_a_header_with_timeout_and_traceparent() -> None:
    seen: list[httpx2.Request] = []
    token = trace_id_var.set("4bf92f3577b34da6a3ce929d0e0e4736")
    try:
        with upstream.client("rates", transport=fake(seen)) as client:
            output = logged(lambda: client.get("/rates"))
            assert client.timeout.read == 3
    finally:
        trace_id_var.reset(token)
    assert seen[0].headers["x-api-key"] == "key-s3cr3t"
    assert seen[0].headers["traceparent"].startswith("00-4bf92f3577b34da6a3ce929d0e0e4736-")
    assert "key-s3cr3t" not in output


def test_api_key_in_a_query_parameter_when_the_list_gives_a_reason() -> None:
    seen: list[httpx2.Request] = []
    with upstream.client("legacy", transport=fake(seen)) as client:
        output = logged(lambda: client.get("/items"))
    assert seen[0].url.params["key"] == "legacy-s3cr3t"
    assert "legacy-s3cr3t" not in output


def test_GR_AUTH_002_basic_on_an_upstream_in_the_identity_provider_is_refused() -> None:
    entries = {
        "schema": 1,
        "upstreams": [{"name": "x", "base-url-env": "X_URL", "mode": "basic", "in-idp": True}],
    }
    with pytest.raises(upstream.UpstreamError, match="GR-AUTH-002"):
        upstream.parse(entries)


def test_oidc_modes_wait_for_the_identity_provider_module() -> None:
    with pytest.raises(upstream.UpstreamError, match="US-15"):
        upstream.client("billing")


def test_GR_AUTH_001_an_upstream_outside_the_list_has_no_client() -> None:
    with pytest.raises(upstream.UpstreamError, match="GR-AUTH-001"):
        upstream.client("unknown")


def test_https_is_required_outside_development_hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CATALOG_URL", "http://catalog.example.com")
    with pytest.raises(upstream.UpstreamError, match="https"):
        upstream.client("catalog")
    monkeypatch.setenv("CATALOG_URL", "http://localhost:9000")
    assert upstream.client("catalog").base_url.host == "localhost"


def test_a_missing_secret_is_named_without_its_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RATES_KEY")
    with pytest.raises(upstream.UpstreamError, match="RATES_KEY"):
        upstream.client("rates")
