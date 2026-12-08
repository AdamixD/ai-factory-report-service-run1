# Research: Report API v1 for the formula sheet

Decisions taken while planning US-01 (#7), 2026-12-08. The product decisions are in
`spec.md` `## Clarifications`; these are the technical ones.

## R1 – The consumer and authentication until US-05

- Decision: every `/v1` route stays behind `app.core.auth.current_principal` (untouched; it
  refuses with 401 until core's OIDC arrives). The service stores and filters by the consumer
  from `Settings.consumer_id`, default `local-dev` (BR-08), not by the principal. Tests and
  gate 3 override `current_principal`, as `tests/contract/conftest.py` already does.
- Rationale: `auth.py` must stay untouched for the core v0.3.0 sync (US-05); BR-08 fixes the
  owner until then.
- Alternatives: read the subject of the principal now – rejected, the stub never returns one
  and US-05 changes the mapping anyway.

## R2 – The security scheme in gate 1

- Decision: the canon declares `oauth2` with the roles as scopes (GR-AUTH-004); the stub in
  `auth.py` exports `bearer`. `api/contract-allowlist.yaml` lists the `security` of the three
  operations and `components/securitySchemes` with that reason; US-05 removes the entries when
  the core v0.3.0 `auth.py` exports the canon's scheme.
- Rationale: the difference comes from a file this feature must not edit; the allowlist is the
  stack's place for an accepted, reviewed difference (ADR-0050).
- Alternatives: a second, non-enforcing `oauth2` dependency in the router – rejected, the
  export would still carry `bearer` and declare roles that nothing checks.

## R3 – Exported schemas equal to the canon

- Decision: Pydantic classes and PEP 695 type aliases carry the canon's names (`ReportFormat`,
  `TemplateVersion`, `Share`, `Mass`, `BatchSize`, `FormulaNumber`, `PhaseLetter`,
  `ProductType`, `UserRef`, `SheetLine`, `FormulaSheet`, `FormulaSheetReportRequest`,
  `ReportRequest`, `ReportMetadata`), so the export has the same components. `ReportRequest`
  exports the canon's `oneOf` with the discriminator while v1 has one type. Where the stack's
  shared `Problem` differs from the canon's (core's `code` and `ProblemError`), or Pydantic
  names a nested object the canon writes inline, the canon – new in this feature – takes the
  stack's equivalent form; the meaning of every operation stays as the spec says.
- Rationale: ADR-0050 measures the code against the canon; the canon is not yet merged, so a
  form change with equal meaning is part of this feature's design, recorded here.

## R4 – 413 before parsing (NFR-03)

- Decision: `max_body_size` of 1 MB (1 048 576 bytes, `Settings.max_body_bytes`) on
  `createReport`, plus an HTTP middleware in `create_app` that answers 413 as a problem when
  `Content-Length` exceeds it. Starlette answers a declared oversize length with a plain-text
  413; the middleware turns that case into `application/problem+json` (GR-ERR-003) before the
  route runs; a streamed body over the limit reaches the problem handler through FastAPI.

## R5 – Non-UUID ids and FastAPI's automatic 422

- Decision: the path parameter is a `str` exported with `format: uuid`; the service parses it
  and answers 404 for anything that is not a UUID (spec edge case). FastAPI adds a 422
  "Validation Error" to every operation with parameters; `create_app` drops that automatic
  response (and its `HTTPValidationError` schemas) from the export when the operation did not
  declare 422 – a `str` path parameter cannot fail validation, so it is never returned.

## R6 – 400, 415 and 422

- Decision: malformed JSON (and a body that is not UTF-8) answers 400 (the canon's
  `BadRequest`), not core's default 422; a body whose `Content-Type` is not JSON answers 415
  through a dependency of `createReport` that runs before the body is validated; schema
  violations answer 422 with `errors[]`. The type and format errors carry the vector's codes
  `report-type-not-supported` and `report-format-not-supported`.

## R7 – Licences of WeasyPrint's dependencies

- Decision: `pillow` 13.0.0 (MIT-CMU, an OSI-approved permissive licence) and `pyphen` 0.19.0
  (GPL-2.0-or-later OR LGPL-2.1-or-later OR MPL-1.1, taken as MPL-1.1, used unmodified) are
  listed as reviewed exceptions in `api/scripts/check_licenses.py` with their evidence, like
  certifi. Both are hard dependencies of WeasyPrint (ADR-0001). Asked of the product owner
  (coordinator) on 2026-12-08.

## R8 – Templates and rendering

- Decision: `app/reports/templates.py` maps (type, format) to a template with its semantic
  version (`1.0.0` for both formula-sheet templates). PDF: the Jinja2 template
  `templates/formula-sheet.html.j2` (autoescape on) rendered to PDF by `app/reports/pdf.py`,
  the only module that imports WeasyPrint (an import-linter contract). CSV: UTF-8 with a header
  row, one row per formula line, written with `csv.writer`; a cell that starts with `=`, `+`,
  `-`, `@`, a tab or a carriage return is prefixed with `'` against formula injection. A
  rendering failure is logged and answers 500 (GR-ERR-004); nothing is stored.
- Alternatives: CSV through a Jinja2 template – rejected, quoting by hand is error-prone.

## R9 – WeasyPrint's system libraries

- Decision: WeasyPrint loads Pango, HarfBuzz and fontconfig at import. The CI runner image
  (ubuntu-latest) has them; macOS development needs `brew install pango` and
  `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib` (recorded in `docs/tech.md`). The container
  image is core US-26 (`docs/core-observations.md` item 6). `app/reports/pdf.py` imports
  WeasyPrint lazily, so the application starts without the libraries and only a PDF render
  needs them.
