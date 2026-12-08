# Implementation Plan: Report API v1 for the formula sheet

**Branch**: `feat/7-contract-v1-v2` (rebased `feat/7-contract-v1`) | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/007-contract-v1/spec.md`

## Summary

US-01 (#7) delivers contract v1 (`contracts/openapi.yaml` 0.1.0), the logical data model with
its DDL, and the backend that serves it: the baseline migration from
`docs/generated/schema.sql` and the slice `api/app/reports/` with `createReport`,
`getReportFile` and `getReportMetadata`. A report is rendered synchronously from a template
kept in the repository – PDF from a Jinja2 HTML template through WeasyPrint (ADR-0001), CSV
through the standard `csv` module with a header row – stored as base64 in `report.content`
for 30 days and served only to its consumer (`local-dev` until US-05). The rule of type and
format pairs (BR-04) is the vector `report-type-format`, enforced by the request schema and
registered in `api/app/invariants.py`. Research: [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.14 (`api/.python-version`), uv

**Primary Dependencies**: FastAPI 0.165.2, Pydantic 2.14, SQLAlchemy 2.1, Alembic; new:
Jinja2 3.1.6 and WeasyPrint 70.0 (ADR-0001), with the licence exceptions of R7

**Storage**: PostgreSQL 16, one table `report` (`docs/data-model.md`); the file as base64
`text` until core offers a binary type (AdamixD/ai-factory-core#309)

**Testing**: pytest (service and rendering tests without a database; repository and
end-to-end tests marked `db`), the invariant vector runner, contract gates 1–3 (oasdiff,
Schemathesis), `scripts.db_checks`

**Target Platform**: Linux container (core US-26 builds the image); macOS for development

**Project Type**: web service (backend only; `api/`)

**Performance Goals**: NFR-01 – p95 under 3 s for a formula-sheet PDF of at most 5 pages
(the load test is a later item; a test bounds one render)

**Constraints**: body ≤ 1 MB (NFR-03, 413 before parsing); JSON logs with the trace id
(NFR-02); fictitious data only in tests (NFR-04); `api/app/core/auth.py` untouched

**Scale/Scope**: three operations, one table, two templates

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status |
|---|---|
| I. Spec-Driven | Pass – spec, plan and tasks in `specs/007-contract-v1/`; branch `feat/7-…` from `develop`; `## Sources` filled |
| II. Specs are history, `docs/` the living state | Pass – `docs/tech.md` (WeasyPrint, macOS library path), `docs/data-model.md` and the roadmap change in the same pull request |
| III. Stable identifiers | Pass – FR-01…FR-10, NFR-01…NFR-05, BR-01…BR-08, ADR-0001 cited, none reused |
| IV. Sources are evidence | Pass – SRC-01@v1 cited, not edited |
| V. Stages and gates | Pass – stage P3; the P4 gate (data model, canon) is this item |
| VI. One API canon | Pass – `contracts/openapi.yaml` is the only canon; no draft under `specs/007-contract-v1/contracts/` (the canon is new in this feature and is its own draft) |
| VII. Core-managed layers | Pass – no managed file changes (`.github/workflows/fastapi.yml`, `api/compose.yaml`, `scripts/`); `api/app/core/auth.py` untouched |
| VIII. Decisions recorded | Pass – ADR-0001 accepted; licence exceptions recorded with evidence (R7) |

Re-check after design: no violation; Complexity Tracking stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/007-contract-v1/
├── spec.md
├── plan.md          this file
├── research.md      decisions R1–R9
├── data-model.md    pointer to docs/data-model.md and the request types
├── quickstart.md    how to run and check the feature
├── checklists/requirements.md
├── tasks.md         /speckit-tasks
└── review.md        af-code-review
```

### Source Code (repository root)

```text
contracts/openapi.yaml            canon 0.1.0 (adjusted only where R3 says)
tests/vectors/report-type-format.json
api/
├── pyproject.toml, uv.lock       + jinja2, weasyprint; import-linter: only app.reports.pdf imports weasyprint
├── migrations/versions/0001_baseline.py   frozen copy of docs/generated/schema.sql
├── scripts/check_licenses.py     EXCEPTIONS for pillow and pyphen (R7)
├── contract-allowlist.yaml       security of the three operations until US-05 (R2)
├── app/
│   ├── main.py                   413 by Content-Length (R4); export without FastAPI's unused 422 (R5)
│   ├── core/problems.py          malformed JSON → 400 (R6)
│   ├── core/settings.py          report_retention_days, consumer_id (local-dev), max_body_bytes
│   ├── routes.py                 includes the reports router
│   ├── invariants.py             report-type-format → pydantic_check(ReportKind)
│   └── reports/
│       ├── router.py             three operations, 415 dependency, Location, Content-Disposition
│       ├── schemas.py            canon schemas (ReportRequest, FormulaSheet, ReportMetadata, …)
│       ├── service.py            ReportService: render, store, read with 404 rules
│       ├── repository.py         insert, get by id and consumer before expiry
│       ├── models.py             Report (table report, constraint names of schema.sql)
│       ├── templates.py          template registry: (type, format) → version and renderer
│       ├── csv_render.py         CSV of the formula sheet
│       ├── pdf.py                the only WeasyPrint import: HTML → PDF
│       └── templates/formula-sheet.html.j2
└── tests/
    ├── test_reports_service.py, test_reports_render.py   no database
    └── test_reports_api.py                                marked db: end to end
```

**Structure Decision**: one domain slice `api/app/reports/` by the stack's conventions
(`docs/structure.md`, "Stack fastapi"); rendering lives in the slice behind the service, with
WeasyPrint isolated in one module.

## Complexity Tracking

No violations.

## Stack fastapi (`api/`)

- **Contract**: `contracts/openapi.yaml` 0.1.0 –
  `POST /v1/reports` `createReport` (201 with `Location`; 400, 401, 403, 413, 415, 422, 500),
  `GET /v1/reports/{id}` `getReportFile` (200 `application/pdf` or `text/csv` with
  `Content-Disposition`; 401, 403, 404) and `GET /v1/reports/{id}/metadata`
  `getReportMetadata` (200 `ReportMetadata`; 401, 403, 404). Decimals (`Share`, `Mass`,
  `BatchSize`) are strings with the canon's patterns through `DecimalString` (ADR-0051).
  The canon changes only to match what the stack exports where the meaning is equal (R3).
- **Domain slice**: `api/app/reports/` – `router.py` validates, sets `Location` and
  `Content-Disposition` and maps; `schemas.py` names its classes and type aliases like the
  canon's schemas; `service.py` (`ReportService`) renders, sets `created_at`/`expires_at`
  and the consumer, stores, and refuses with `DomainError("report-not-found", …, 404)`;
  `repository.py` holds the queries; `models.py` the `Report` model. Included in
  `api/app/routes.py` under `/v1` behind `current_principal`.
- **Data**: table `report` of `docs/data-model.md`; migration `0001_baseline.py` from
  `uv run python -m scripts.baseline_migration`; no model change.
- **Upstreams**: none – formula-maker calls this service, not the reverse;
  `contracts/upstreams.yaml` is not needed.
- **Tests**: service and rendering tests without a database; repository and end-to-end tests
  marked `db` on the PostgreSQL of `api/compose.yaml`; the vector `report-type-format` through
  `tests/test_invariants.py`; contract gates 1–3 and the schema comparison (CI `API database`).
- **Checks**: `uv run ruff check --ignore-noqa .`, `uv run ruff format --check .`,
  `uv run mypy`, `uv run lint-imports`, `uv run python -m scripts.check_licenses`,
  `uv run pytest`, `uv run python -m scripts.db_checks`, `uv run python -m scripts.gates all`
  in `api/` (CI `API lint`, `API test`, `API database`). WeasyPrint needs Pango at run time:
  on the CI runner from the image, on macOS `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`.
