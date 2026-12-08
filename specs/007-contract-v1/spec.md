# Feature Specification: Report API v1 for the formula sheet

**Feature Branch**: `feat/7-contract-v1`

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "US-01 (#7): contract v1 in `contracts/openapi.yaml` – create a report, get its file, get its metadata; OAuth2 client credentials with the roles `Report.Writer` and `Report.Reader` as scopes; a JSON Schema of the data per report type (`formula-sheet`); problem+json errors – and the logical data model with its generated DDL (af-derive-model, stage P3). Widened on 2026-12-07 to the migration and the three operations with PDF and CSV rendering and storage (US-02 and US-03 absorbed), because in a fastapi product the contract can land only with its implementation (AdamixD/ai-factory-core#311)."

## Clarifications

### Session 2026-12-07

Feature grilling of US-01, answered by the coordinator session as the maintainer's proxy (round 1, all twelve recommendations accepted).

- Q: How is the rendered file stored, given that core's logical model has no binary type? → A: As base64 in a `text` column in v1. A `binary` type is requested in core (AdamixD/ai-factory-core#309); the column switches to it through a model change when core ships it.
- Q: What are the data of a `formula-sheet` request? → A: formula-maker's `FormulaSheet` (its contract 0.1.0, operation `getFormulaSheet`), field for field. Decimals are strings with a pattern (core ADR-0051): shares in % with up to three decimal places, masses and the batch size in g with up to one. formula-maker's contract still has them as numbers; that difference is a follow-up on formula-maker's side.
- Q: How far does validation go? → A: Shape only: the contract's JSON Schema of the type. No cross-field checks (sum of shares, totals); formula-maker owns those.
- Q: Are the request data stored? → A: No. Only the rendered file and its metadata.
- Q: What is a template version? → A: A semantic version (`1.0.0`) per template, kept with the template in the repository; not the service release.
- Q: What does creating a report answer? → A: 201 with the report's metadata (id, type, format, template version, creation and expiry times) and `Location: /v1/reports/{id}`. The consumer is not exposed. The request is `{type, format, data}`, one schema per type, chosen by `type`.
- Q: How is the file returned? → A: With the content type of its format and `Content-Disposition: attachment; filename="<type>-<id>.<format>"`.
- Q: Which errors does the contract declare? → A: Problem Details: 400 malformed JSON, 401 no valid token, 403 missing role, 404 unknown, expired or another consumer's report, 413 body over 1 MB, 415 body not JSON, 422 invalid data (`errors[]` with `pointer`, `code`, `detail`), 500 rendering failed.
- Q: Which version does the contract carry? → A: `info.version` 0.1.0 with paths under `/v1`: 0.x until the backend is accepted; `/v1` is the major path of NFR-05.
- Q: How is security declared? → A: An `oauth2` client-credentials scheme whose scopes are the role names `Report.Writer` and `Report.Reader` (core GR-AUTH-004, planned in core #303); create needs `Report.Writer`, both reads `Report.Reader`. The token URL is the identity provider's per environment. Every operation declares it now; enforcement comes with US-05.
- Q: Which invariant vectors? → A: One, `report-type-format` (BR-04): the supported pairs of type and format, with the codes `report-type-not-supported` and `report-format-not-supported`. No other business rule maps an input to valid or invalid.
- Q: Can the contract merge before the backend? → A: No. CI `API database` needs migrations equal to `schema.sql` and an application that serves every canon operation; weakening the gates was rejected. US-01 therefore delivers the migration and the three operations, with PDF and CSV rendering and storage (US-02 and US-03 absorbed; coordinator as the maintainer's proxy, round 2). It merges only after the maintainer decides ADR-0001 (accepted on 2026-12-07 in #8).
- Q: Which tables? → A: One, `report`: id, consumer, type, format, template version, content (base64), content size, creation and expiry times. Templates live in the repository and are not stored.

## User Scenarios & Testing *(mandatory)*

The users of this feature are the developers of consumer products (formula-maker first) and of this service: they build against the contract and call the service that implements it.

### User Story 1 - Create a formula sheet report (Priority: P1)

A consumer sends the formula sheet data of an approved formula version, names the format (`pdf` or `csv`) and receives the new report's identity and metadata, with the address of its file.

**Why this priority**: It is the one operation that produces value; the reads only return what it made (FR-01, FR-05).

**Independent Test**: Validate a sample request and response against `contracts/openapi.yaml`; the request passes the `formula-sheet` schema and the 201 response matches the metadata schema; posting it to the service returns that response (quickstart scenarios 1–4, gate 3).

**Acceptance Scenarios**:

1. **Given** formula sheet data that match the schema, **When** the consumer posts `{type: formula-sheet, format: pdf, data}` to `/v1/reports`, **Then** the contract answers 201 with id, type, format, templateVersion, createdAt and expiresAt, and a `Location` header.
2. **Given** data with a share of four decimal places, **When** they are posted, **Then** the contract answers 422 with an `errors[]` entry whose `pointer` names the share.
3. **Given** the format `xlsx`, **When** it is posted, **Then** the contract answers 422 with the code `report-format-not-supported`.

---

### User Story 2 - Retrieve the file and the metadata (Priority: P2)

The consumer that created a report downloads its file, or reads its metadata, until it expires.

**Why this priority**: Without the reads a created report is useless, but they depend on creation (FR-02, FR-03).

**Independent Test**: The contract declares `GET /v1/reports/{id}` with `application/pdf` and `text/csv` responses and `GET /v1/reports/{id}/metadata` with the metadata schema, each with 404; the service serves a created report's file and metadata and answers 404 for an unknown, foreign or expired one (quickstart scenario 5).

**Acceptance Scenarios**:

1. **Given** a report of the consumer that has not expired, **When** it requests `/v1/reports/{id}`, **Then** the contract answers 200 with the file in the content type of its format.
2. **Given** an expired report, or one of another consumer, **When** it is requested, **Then** the contract answers 404 (FR-08, FR-09, BR-01, BR-07).

---

### User Story 3 - Know the security and the errors (Priority: P3)

A consumer developer learns from the contract which credentials and role each operation needs and how errors look.

**Why this priority**: Consumers can integrate before enforcement (US-05), but must not have to change when it arrives (FR-10).

**Independent Test**: Every operation declares the `oauth2` scheme with exactly one role; every error response is `application/problem+json`.

**Acceptance Scenarios**:

1. **Given** the contract, **When** a developer reads `POST /v1/reports`, **Then** it requires the role `Report.Writer`, and both reads require `Report.Reader`.
2. **Given** a request body over 1 MB, **When** it is posted, **Then** the contract answers 413 (NFR-03).

### Edge Cases

- A request names a type other than `formula-sheet` (`bom` is planned, FR-13): 422 with `report-type-not-supported`.
- A body that is not JSON: 415; malformed JSON: 400.
- A report exists but rendering failed: no report is created; 500 with a problem document (lifecycle in `docs/domain-model.md`).
- An id that is not a UUID: 404, as for an unknown report (no hint of existence).
- `supersededBy` is null for the version in force and an object for a superseded one; both are valid.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The contract MUST declare `POST /v1/reports`, `GET /v1/reports/{id}` and `GET /v1/reports/{id}/metadata`, each with `operationId`, `summary`, `tags` and `x-fr` (FR-01, FR-02, FR-03).
- **FR-002**: The request of `POST /v1/reports` MUST be `{type, format, data}`, one schema per report type chosen by `type`; v1 has only `formula-sheet`, with the formats `pdf` and `csv` (FR-05, FR-06, FR-07, BR-04).
- **FR-003**: The `formula-sheet` data schema MUST hold formula-maker's `FormulaSheet` fields, with every fixed-precision decimal as a string with a pattern (core ADR-0051).
- **FR-004**: The metadata schema MUST hold id (UUID, read-only), type, format, templateVersion (semantic version), createdAt and expiresAt; the consumer MUST NOT appear (FR-03, FR-04).
- **FR-005**: Every operation MUST declare the `oauth2` client-credentials scheme with the role it needs as its scope: `Report.Writer` to create, `Report.Reader` to read (FR-10, core GR-AUTH-003).
- **FR-006**: Every 4xx and 5xx response MUST be `application/problem+json`; 422 MUST carry `errors[]` with `pointer`, `code` and `detail` (core contract rules).
- **FR-007**: The contract MUST name the invariant `report-type-format` in `x-invariants` where type and format are enforced, and `tests/vectors/report-type-format.json` MUST hold its cases (core FR-29).
- **FR-008**: `docs/data-model.md` MUST describe the table `report`, and `docs/generated/schema.sql` MUST be generated from it (core ADR-0038).
- **FR-009**: This feature changes `contracts/openapi.yaml`, the only API canon (core ADR-0024, ADR-0050).
- **FR-010**: The service MUST implement the three operations as the canon declares them, so that CI `API database` passes: the migrations produce `docs/generated/schema.sql`, and contract gates 1 (structure) and 3 (behaviour) pass.
- **FR-011**: Creating a report MUST render it with the current template of its type and format: PDF from an HTML template (ADR-0001), CSV as UTF-8 with a header row; store the file with its metadata, `expires_at` = `created_at` + 30 days, and the consumer `local-dev` until US-05 (FR-01, FR-04, FR-06, FR-07, BR-03, BR-08).
- **FR-012**: Reading a report MUST answer 404 for an unknown id, a report of another consumer, or one at or after its expiry (FR-08, FR-09, BR-01, BR-07).
- **FR-013**: A body over 1 MB MUST be refused with 413 before it is parsed (NFR-03); every log line of a request MUST carry its trace id (NFR-02).

### Key Entities

- **Report**: one generated document of a report type in one format, for one consumer, with the template version that rendered it, kept 30 days (table `report`).
- **Report request**: the type, the format and the data of the type; not stored.
- **Formula sheet data**: the data of one approved or superseded formula version for one batch size, as formula-maker hands them over.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `contracts/openapi.yaml` passes the pinned OpenAPI validator and CI `Contract`.
- **SC-002**: `python3 scripts/data_model_ddl.py --check` and `python3 scripts/ci/check_vectors.py` pass.
- **SC-003**: A sample formula sheet in the shape of formula-maker's `getFormulaSheet` response, with its decimals as strings, validates against the `formula-sheet` schema without other changes.
- **SC-005**: CI `API lint`, `API test` and `API database` pass on the pull request.
- **SC-004**: Every Must FR of E1 that the contract serves (FR-01, FR-02, FR-03, FR-05, FR-10) is named by an `x-fr` of an operation.

## Assumptions

- The backend is written in `api/` by the `af-fastapi` conventions (`docs/tech.md`, `docs/structure.md`); the purge (US-04) and authentication enforcement (US-05) are later items.
- `api/app/core/auth.py` stays untouched until the core v0.3.0 sync.
- The token URL depends on the environment's identity provider; the contract carries a relative placeholder and says so.
- Reports are small (a formula sheet PDF of at most 5 pages, NFR-01), so base64 in a text column is acceptable for v1.

## Sources *(mandatory)*

| Source | Reference | Used for |
|---|---|---|
| #7 | US-01 issue, 2026-12-07 | scope of the feature |
| E1, US-01 | `docs/roadmap.md` | the item and its place in the epic |
| FR-01, FR-02, FR-03, FR-05, FR-06, FR-07, FR-08, FR-09, FR-10 | `docs/requirements/requirements.md` | the operations, formats, retention, ownership and security |
| FR-04, FR-13 | `docs/requirements/requirements.md` | templates recorded per report; the planned `bom` type |
| NFR-01, NFR-02, NFR-03, NFR-04, NFR-05 | `docs/requirements/requirements.md` | render time, trace id in logs, body limit, fictitious data, versioned contract |
| BR-01–BR-08 | `docs/domain-model.md` | ownership, template versions, retention, type and format pairs |
| ADR-0001 | `docs/adr/ADR-0001-render-pdf-with-weasyprint.md` (accepted 2026-12-07) | PDF rendered from HTML templates |
| SRC-01@v1 | §Wymagania (szkic), §Kontrakty z innymi produktami | the original request for the service and its contracts |
| core ADR-0051, GR-AUTH-003, GR-AUTH-004 (core #303) | ai-factory-core v0.2.1; #303 in progress | decimals as strings; OIDC only; roles as client-credentials scopes |
| AdamixD/ai-factory-core#309 | opened 2026-12-07 | the missing binary type of the logical model |
| formula-maker contract 0.1.0 | `contracts/openapi.yaml`, `getFormulaSheet`, schema `FormulaSheet` (formula-maker develop, 2026-12-07) | the formula sheet data |
