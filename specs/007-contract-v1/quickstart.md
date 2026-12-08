# Quickstart: Report API v1 for the formula sheet

## Prerequisites

- uv, Docker; Pango for WeasyPrint (`brew install pango` on macOS, then
  `export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`).
- `api/.env` copied from `api/.env.example` with `DB_PASSWORD` set.

## Run the checks (in `api/`)

```bash
uv sync --locked
docker compose -f compose.yaml up -d --wait db
uv run ruff check --ignore-noqa . && uv run ruff format --check . && uv run mypy && uv run lint-imports
uv run python -m scripts.check_licenses
uv run pytest
uv run python -m scripts.db_checks
uv run python -m scripts.gates all
```

Expected: every command exits 0.

## Scenarios (covered by `tests/test_reports_api.py`, marked `db`)

1. Post the sample formula sheet (fictitious, NFR-04) as `pdf` → 201, `Location:
   /v1/reports/<id>`, metadata with `templateVersion` `1.0.0` and `expiresAt` 30 days after
   `createdAt`; `GET` the location → 200 `application/pdf` starting with `%PDF`.
2. The same as `csv` → the file is UTF-8 with the header row and one row per formula line.
3. A share `"12.3456"` → 422 with `pointer` at the share; format `xlsx` → 422 with code
   `report-format-not-supported`; type `bom` → 422 with `report-type-not-supported`.
4. A body over 1 MB → 413 problem; `text/plain` body → 415; `{"type":` → 400.
5. An unknown id, a non-UUID id, a report of another consumer or an expired one → 404.

The running service answers 401 to every `/v1` request until US-05 configures OIDC; the
scenarios run with the principal overridden, as gate 3 does.
