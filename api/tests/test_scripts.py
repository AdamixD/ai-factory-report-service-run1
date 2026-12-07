"""The package's scripts refuse what they must (spec 195: AC US1/5, US2/6, US2/7, US3/6)."""

from __future__ import annotations

import email.message
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import baseline_migration, check_licenses, db_checks, gates
from tests.rules.lint import API

SCHEMA = "CREATE TABLE thing (\n    id uuid NOT NULL\n);\nCREATE TYPE kind AS ENUM ('a');\n"


def test_the_baseline_is_a_frozen_copy_of_schema_sql(tmp_path: Path) -> None:
    schema, versions = tmp_path / "schema.sql", tmp_path / "versions"
    versions.mkdir()
    schema.write_text(SCHEMA, encoding="utf-8")
    target = baseline_migration.write_baseline(schema, versions)
    text = target.read_text(encoding="utf-8")
    assert target.name == "0001_baseline.py"
    assert SCHEMA in text
    assert 'op.execute("DROP TYPE IF EXISTS kind CASCADE")' in text
    assert text.index("DROP TYPE IF EXISTS kind") < text.index("DROP TABLE IF EXISTS thing")
    compile(text, str(target), "exec")


def test_a_second_baseline_and_a_missing_schema_are_refused(tmp_path: Path) -> None:
    schema, versions = tmp_path / "schema.sql", tmp_path / "versions"
    versions.mkdir()
    with pytest.raises(baseline_migration.BaselineRefused, match="missing"):
        baseline_migration.write_baseline(schema, versions)
    schema.write_text(SCHEMA, encoding="utf-8")
    (versions / "0001_baseline.py").write_text("", encoding="utf-8")
    with pytest.raises(baseline_migration.BaselineRefused, match="migrations exist"):
        baseline_migration.write_baseline(schema, versions)


class FakeDistribution:
    def __init__(self, name: str, version: str, expression: str | None) -> None:
        self.name, self.version = name, version
        self.metadata = email.message.Message()
        if expression:
            self.metadata["License-Expression"] = expression


def test_a_licence_outside_the_allowlist_is_named() -> None:
    dists = [
        FakeDistribution("good", "1.0", "MIT"),
        FakeDistribution("copyleft", "2.1", "LGPL-3.0-only"),
        FakeDistribution("tool", "3.0", "MPL-2.0"),
        FakeDistribution("unknown", "0.1", None),
    ]
    found = check_licenses.problems(dists, runtime={"good", "copyleft"})  # type: ignore[arg-type]
    assert found == [
        "copyleft==2.1 (runtime): licence 'LGPL-3.0-only' is not allowed (ADR-0024)",
        "unknown==0.1 (development): no licence in its metadata; review it and add it to EXCEPTIONS",
    ]


def test_licence_expressions() -> None:
    assert check_licenses.allowed("MIT OR GPL-3.0", dev=False)
    assert not check_licenses.allowed("MIT AND GPL-3.0", dev=False)
    assert check_licenses.allowed("MPL-2.0", dev=True)
    assert not check_licenses.allowed("MPL-2.0", dev=False)


@pytest.fixture
def no_canon(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    roadmap = tmp_path / "roadmap.md"
    monkeypatch.setattr(gates, "CANON", tmp_path / "openapi.yaml")
    monkeypatch.setattr(gates, "ROADMAP", roadmap)
    return roadmap


def test_the_gates_skip_only_while_nothing_is_exposed(
    no_canon: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gates, "exported", lambda: {"paths": {}})
    assert gates.precondition() == "skip"


def test_a_path_without_a_canon_fails(no_canon: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gates, "exported", lambda: {"paths": {"/v1/things": {}}})
    assert "1 path(s) but contracts/openapi.yaml does not exist" in str(gates.precondition())


def test_from_stage_p4_a_missing_canon_fails(no_canon: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gates, "exported", lambda: {"paths": {}})
    no_canon.write_text(
        "# Roadmap\n\n## Stage\n- Current: P4\n- Stages: P0a, P0b, P3, P4, P5\n", encoding="utf-8"
    )
    assert "stage P4: a product that provides api needs contracts/openapi.yaml" in str(gates.precondition())
    no_canon.write_text("# Roadmap\n\n## Stage\n- Current: P3\n", encoding="utf-8")
    assert gates.precondition() == "skip"


def test_without_postgresql_database_tests_fail_with_the_hint(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC US2/7: a missing database fails the run, never skips it (ADR-0055)."""
    monkeypatch.setenv("DB_PORT", "1")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-rE",
            "--tb=short",
            "tests/test_db.py::test_the_database_is_postgresql_16",
        ],
        cwd=API,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0, result.stdout
    assert "docker compose -f api/compose.yaml up -d --wait db" in result.stdout
    assert "skipped" not in result.stdout


class FakeRevision:
    def __init__(self, revision: str, down_revision: str | tuple[str, ...] | None) -> None:
        self.revision, self.down_revision = revision, down_revision


def test_squawk_lints_each_migration_alone_and_skips_a_merge(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC US2/4: Squawk reads each migration's SQL alone; a merge revision does not crash it."""
    history = [  # newest first, as Alembic walks them
        FakeRevision("0004", ("0002", "0003")),
        FakeRevision("0003", "0001"),
        FakeRevision("0002", "0001"),
        FakeRevision("0001", None),
    ]
    steps: list[str] = []

    class Scripts:
        def walk_revisions(self) -> list[FakeRevision]:
            return history

    def upgrade(_config: object, step: str, sql: bool) -> None:
        assert sql
        steps.append(step)
        sys.stdout.write("SELECT 1;\n")  # no CREATE or ALTER: nothing for Squawk to read

    monkeypatch.setattr("alembic.script.ScriptDirectory.from_config", lambda _config: Scripts())
    monkeypatch.setattr("alembic.command.upgrade", upgrade)
    assert db_checks.squawk() == []
    assert steps == ["0001", "0001:0002", "0001:0003"]
