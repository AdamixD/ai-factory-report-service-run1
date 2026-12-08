# Tasks: Report API v1 for the formula sheet

**Input**: `specs/007-contract-v1/` – spec.md, plan.md, research.md (R1–R9), data-model.md,
quickstart.md
**Tests**: requested – the spec's success criteria SC-005 need CI `API test` and
`API database`, and the stack's checks (vector runner, contract gates) are tests.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [ ] T001 Add `jinja2==3.1.6` and `weasyprint==70.0` to `api/pyproject.toml` and `api/uv.lock`
  (ADR-0001), and the reviewed licence exceptions for pillow and pyphen in
  `api/scripts/check_licenses.py` (research R7)
- [x] T002 [P] Add an import-linter contract "only app.reports.pdf imports weasyprint" in
  `api/pyproject.toml` (research R8)
- [x] T003 [P] Record WeasyPrint's system libraries and the macOS library path in
  `docs/tech.md`, section "Stack fastapi" (research R9)

## Phase 2: Foundational

- [x] T004 Generate the baseline migration `api/migrations/versions/0001_baseline.py` with
  `uv run python -m scripts.baseline_migration` from `docs/generated/schema.sql`
- [x] T005 Write the `Report` model in `api/app/reports/models.py` with every column of
  data-model.md `Report.id`, `Report.consumer_id`, `Report.report_type`,
  `Report.report_format`, `Report.template_version`, `Report.content`,
  `Report.content_size`, `Report.created_at`, `Report.expires_at` and the constraint names of
  `docs/generated/schema.sql`; `uv run python -m scripts.db_checks` passes
- [x] T006 Add `consumer_id` (`local-dev`, BR-08; data-model.md `Report.consumer_id`),
  `report_retention_days` (30; data-model.md `Report.expires_at`) and `max_body_bytes`
  (1 048 576) to `api/app/core/settings.py`
- [x] T007 Map malformed JSON and a non-UTF-8 body to 400 in `api/app/core/problems.py`
  (research R6)
- [x] T008 In `api/app/main.py`: 413 problem when `Content-Length` exceeds `max_body_bytes`
  (R4), and drop FastAPI's automatic 422 from operations that did not declare it (R5)
- [x] T009 Write the canon's schemas in `api/app/reports/schemas.py`: `ReportFormat`,
  `ReportType`, `TemplateVersion`, `Share`, `Mass`, `BatchSize`, `FormulaNumber`,
  `PhaseLetter`, `ProductType`, `UserRef`, `SheetLine`, `FormulaSheet`,
  `FormulaSheetReportRequest`, `ReportRequest` (canon `oneOf` with discriminator) and
  `ReportMetadata`; type and format errors carry the codes `report-type-not-supported` and
  `report-format-not-supported` (research R3, R6)
- [x] T010 Register `report-type-format` in `api/app/invariants.py` with `pydantic_check` over
  the request's type and format types; `uv run pytest tests/test_invariants.py` passes

**Checkpoint**: migration, model, schemas and the vector are in place.

## Phase 3: User Story 1 – Create a formula sheet report (P1) 🎯 MVP

**Goal**: `POST /v1/reports` renders a formula sheet as PDF or CSV, stores it and answers 201
with metadata and `Location`.
**Independent test**: quickstart scenarios 1–4.

- [x] T011 [P] [US1] Template registry with versions `1.0.0` in
  `api/app/reports/templates.py` (data-model.md `Report.template_version`; FR-04)
- [x] T012 [P] [US1] HTML template `api/app/reports/templates/formula-sheet.html.j2` and the
  WeasyPrint wrapper `api/app/reports/pdf.py` (lazy import; FR-06, ADR-0001)
- [x] T013 [P] [US1] CSV renderer `api/app/reports/csv_render.py`: UTF-8, header row, one row
  per formula line, formula-injection guard (FR-07, research R8)
- [x] T014 [US1] Repository insert in `api/app/reports/repository.py`
- [x] T015 [US1] `ReportService.create` in `api/app/reports/service.py`: render with the
  current template, `id` = uuid4, `content` = base64 and `content_size` (data-model.md
  `Report.content`, `Report.content_size`), `expires_at` = `created_at` + 30 days
  (data-model.md `Report.expires_at`), consumer from settings; a rendering failure is logged
  and re-raised (500)
- [x] T016 [US1] `createReport` in `api/app/reports/router.py` with the 415 dependency,
  `max_body_size`, 201 and `Location`; include the router in `api/app/routes.py`
- [x] T017 [P] [US1] Rendering tests without a database in
  `api/tests/test_reports_render.py` (PDF starts with `%PDF`, CSV header and rows, injection
  guard)
- [x] T018 [US1] End-to-end tests marked `db` for create, 400, 413, 415, 422 codes in
  `api/tests/test_reports_api.py`

## Phase 4: User Story 2 – Retrieve the file and the metadata (P2)

**Goal**: the consumer reads its report's file and metadata until it expires.
**Independent test**: quickstart scenario 5.

- [x] T019 [US2] Repository read by id and consumer before expiry in
  `api/app/reports/repository.py` (data-model.md `Report.consumer_id`, `Report.expires_at`;
  BR-01, BR-07)
- [x] T020 [US2] `ReportService.get` in `api/app/reports/service.py`: non-UUID, unknown,
  foreign or expired → `DomainError("report-not-found", …, 404)` (FR-08, FR-09)
- [x] T021 [US2] `getReportFile` (content type of the format, `Content-Disposition`) and
  `getReportMetadata` in `api/app/reports/router.py`
- [x] T022 [US2] Service tests without a database in `api/tests/test_reports_service.py` and
  end-to-end read tests marked `db` (404 for each case) in `api/tests/test_reports_api.py`

## Phase 5: User Story 3 – Security and errors in the contract (P3)

**Goal**: the export matches the canon; the only accepted difference is the security scheme
until US-05.
**Independent test**: `uv run python -m scripts.gates all` passes.

- [x] T023 [US3] `api/contract-allowlist.yaml` with the security of the three operations and
  `components/securitySchemes`, reason R2
- [x] T024 [US3] Run gates 1–3; align the code (or, where research R3 allows, the canon's form
  in `contracts/openapi.yaml`) until they pass

## Phase 6: Polish

- [x] T025 [P] A trace id on every log line of a request, checked in
  `api/tests/test_reports_api.py` (NFR-02)
- [x] T026 [P] One PDF render of the sample within 3 s in `api/tests/test_reports_render.py`
  (NFR-01, a bound, not the load test)
- [ ] T027 Run every check of quickstart.md; update `docs/core-observations.md` with what
  core should learn from this slice

## Dependencies

Setup → Foundational → US1 → US2 → US3 → Polish. US2 needs the stored reports of US1; US3
measures the finished operations. Within US1, T011–T013 and T017 run in parallel.

## Implementation strategy

MVP is US1 (create); US2 and US3 complete the canon, which must be served whole before the
pull request can be green (core #311), so all phases land in one pull request.
