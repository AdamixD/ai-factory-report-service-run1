# Review record: 007-contract-v1

## Round 1 – 2026-12-08 – `3079c38`

Axes: spec, standards, contract, data

Reviewers: subagent, claude-opus-5-5

| ID | Severity | Axis | Location | Cites | Finding | Status |
|---|---|---|---|---|---|---|
| R1-1 | P1 | spec | contracts/openapi.yaml:32 | SC-004 | No operation names FR-10 in its `x-fr`, although every operation declares the FR-10 role through `security` (also found by the contract axis). | open |
| R1-2 | P1 | spec | specs/007-contract-v1/tasks.md:12 | I | T001 is open: the licence exceptions for pillow and pyphen (research R7) are not in `api/scripts/check_licenses.py`. | open |
| R1-3 | P1 | spec | api/tests/test_reports_api.py | AC US3/1 | Nothing tests or records that `createReport` needs `Report.Writer` and both reads `Report.Reader`; gate 1 allowlists exactly the security of the three operations. | open |
| R1-4 | P1 | data | docs/data-model.md:26 | core ADR-0038 | `report.content` is classed `confidential`, but the rendered sheet names people (`approvedBy`, `decidedBy`), so the column holds personal data. | open |
| R1-5 | P2 | standards | api/app/reports/schemas.py:60 | – | The JSON-type validators (`_string_matching`, `_json_number`, strict `Flag`) and the `+json` branch of `require_json` have no targeted tests. | open |
| R1-6 | P2 | spec | specs/007-contract-v1/spec.md:85 | – | The edge case `supersededBy` as an object is untested; the template's "Superseded by" branch never renders in a test. | open |
| R1-7 | P2 | spec | specs/007-contract-v1/spec.md:134 | I | `## Sources` omits FR-04, FR-13, NFR-01 and NFR-02, which the spec relies on. | open |
| R1-8 | P2 | data | docs/data-model.md:22 | core ADR-0038 | The limit `length 1..200` of `consumer_id` is backed by no FR, rule or source. | open |
| R1-9 | P2 | data | docs/domain-model.md:51 | core ADR-0038 | BR-05 is cited nowhere in `docs/data-model.md`. | open |
| R1-10 | P3 | standards | api/app/main.py:75 | – | The 413 detail hard-codes "1 MB" and the route reads the limit at import while the middleware reads it in `create_app`. | open |
| R1-11 | P3 | standards | api/app/reports/service.py:74 | – | `logger.exception` then `raise` logs a second traceback after the app-wide handler's. | open |
| R1-12 | P3 | standards | api/tests/test_reports_render.py:31 | – | A wall-clock assertion in the unit suite can fail on a loaded runner. | open |
| R1-13 | P3 | standards | api/contract-allowlist.yaml:6 | – | `GR-AUTH-004` is not a rule of this repository; cite it as core GR-AUTH-004, planned in core #303. | open |
| R1-14 | P3 | spec | specs/007-contract-v1/spec.md:33 | – | Parts of the spec still describe a contract-only feature (users, independent tests, checklist). | open |
| R1-15 | P3 | spec | specs/007-contract-v1/tasks.md:105 | – | T027 is open although its core-observations update is in the range. | open |
| R1-16 | P3 | data | docs/data-model.md:33 | core ADR-0038 | The lifecycle as a computed value instead of a status column is not recorded as a decision or a core observation. | open |
| R1-17 | P3 | data | docs/data-model.md:22 | core ADR-0038 | The Origin of `consumer_id` does not name the identity provider as the owner. | open |
| R1-18 | P3 | data | docs/data-model.md:27 | – | `content_size` cites FR-02, which says nothing about size. | open |
| R1-19 | P3 | data | docs/domain-model.md:23 | core ADR-0038 | The domain model marks type, format, template and template version as stored, but none is a table. | open |
| R1-20 | P3 | data | api/app/core/settings.py:34 | BR-03 | `report_retention_days` can be overridden although BR-03 fixes 30 days. | open |
| R1-21 | P3 | data | docs/data-model.md:44 | – | The computed value's constraint `an existing report` is not a format constraint form. | open |

Verdict: blocked
