# Roadmap – report-service

## Stage
- Current: P3
- Stages: P0a, P0b, P3, P4, P5
- Gate: P4 – the logical data model `docs/data-model.md` with `docs/generated/schema.sql` passing CI `Data model`, and a valid `contracts/openapi.yaml` 0.x (af-derive-model, US-01)
- Done when: `python3 scripts/data_model_ddl.py --check` passes and `contracts/openapi.yaml` passes the validator and CI `Contract`

## Now
| ID | Item | FR | After | State | Issue | Notes |
|---|---|---|---|---|---|---|
| E1 | Report API v1: data model, contract v1 and backend for the formula sheet | FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-08, FR-09, FR-10 | – | in-progress | #6 | – |
| T-01 | Sync ai-factory-core v0.2.1, which fixes the red `Secrets` check on `develop` (core #296) | – | – | done | #4 | merged by hand in PR #5 with the maintainer's consent: the merge train refused it for the missing `Core sync` run (core #307, `docs/core-observations.md` items 1 and 8) |
| US-01 | Report API v1 for the formula sheet: contract v1 (`contracts/openapi.yaml`: create, file, metadata; OIDC client credentials with the roles `Report.Writer` and `Report.Reader`; the formula-sheet schema), data model (af-derive-model), migration, and the three operations that render the formula sheet as PDF and CSV, store it and return its file and metadata | FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-10 | T-01 | in-progress | #7 | absorbs US-02 and US-03: in a fastapi product the contract can land only with its implementation (core #311, `docs/core-observations.md` item 9); ADR-0001 (WeasyPrint) must be decided before it merges; until US-05 every report belongs to the consumer `local-dev` (BR-08); the formula-sheet payload agreed with formula-maker (its E3) |
| US-02 | Formula sheet PDF: render, store and return the file and its metadata | FR-01, FR-02, FR-03, FR-04, FR-06 | US-01 | dropped | – | merged into US-01 (#7): the contract lands with its implementation (core #311) |
| US-03 | CSV format of the formula sheet | FR-07 | US-02 | dropped | – | merged into US-01 (#7): the contract lands with its implementation (core #311) |
| US-04 | Retention: daily purge after 30 days | FR-08 | US-01 | planned | – | – |
| US-05 | Enforce OIDC authentication and the roles, and reports owned per consumer | FR-09, FR-10 | US-01 | planned | – | after the core v0.3.0 sync (core US-15, core #303, part 15a); `api/app/core/auth.py` stays untouched until then |

## Next
| ID | Item | FR | After | State | Issue | Notes |
|---|---|---|---|---|---|---|
| E2 | Change requests after v1: completion webhook (minor), asynchronous generation (contract v2), XLSX and its later withdrawal | FR-11 | E1 | planned | – | pilot scenarios of SRC-01@v1 §Zmiany wymagań, run through af-requirements as CRs |

## Later
| ID | Item | FR | After | State | Issue | Notes |
|---|---|---|---|---|---|---|
| E3 | Bill of materials report type for blade-maker | FR-13 | E1 | deferred | – | returns when blade-maker starts; minor contract version |
| E4 | Per-consumer rate limits | FR-12 | E1 | deferred | – | returns with real load or a second consumer |
