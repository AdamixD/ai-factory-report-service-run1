# Requirements register

Single register of functional (FR) and non-functional (NFR) requirements. The
`af-requirements` skill maintains it.

Rules:
- IDs are never reused. A changed requirement gets a new row; the old row becomes `deprecated (→ FR-NN)`.
- New rows are appended at the end of their table, with the next free ID on `develop`.
- Acceptance criteria use EARS (`WHEN … THE SYSTEM SHALL …`, `IF … THEN …`, `WHILE …`).
- Status flow: `proposed → accepted → implemented → verified`, or `deprecated (→ ID)`.
- Source cites a source material as `SRC-NN@vN §<section>` (`docs/sources/README.md`).
- Changes after the baseline are change requests `CR-NNN` in `changes.md`; Source cites them.
- CI (`Document IDs`) rejects duplicate IDs; CI (`Sources`) rejects citations of unknown sources.

## Functional requirements

| ID | Requirement | MoSCoW | Phase | Acceptance criterion (EARS) | Source | Status |
|---|---|---|---|---|---|---|
| FR-01 | Create a report | Must | R1 | WHEN a consumer posts a report type, a report format and data that are valid for that type to `/v1/reports` THE SYSTEM SHALL render the report synchronously, store it and return 201 with its id, type, format, template version, creation time and expiry time and a `Location` header | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| FR-02 | Retrieve a report file | Must | R1 | WHEN the consumer that created a report requests `/v1/reports/{id}` before the report expires THE SYSTEM SHALL return the file with the content type of its format (`application/pdf`, `text/csv`) | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| FR-03 | Retrieve report metadata | Must | R1 | WHEN the consumer that created a report requests `/v1/reports/{id}/metadata` before the report expires THE SYSTEM SHALL return its id, type, format, template version, creation time and expiry time as JSON | product grilling 2026-12-07 | accepted |
| FR-04 | Templates kept in the repository and recorded per report | Must | R1 | WHEN a report is created THE SYSTEM SHALL render it with the template version of its type and format that is current in the deployed release and record that version with the report | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| FR-05 | Formula sheet report type | Must | R1 | WHEN a request names the type `formula-sheet` THE SYSTEM SHALL validate its data against the formula-sheet schema of the contract and, IF the data do not match, THEN return 422 with a problem document naming each invalid field | product grilling 2026-12-07; SRC-01@v1 §Użytkownicy i problem | accepted |
| FR-06 | PDF format | Must | R1 | WHEN a request names the format `pdf` THE SYSTEM SHALL produce a PDF rendered from the HTML template of the report type | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| FR-07 | CSV format | Must | R1 | WHEN a request names the format `csv` THE SYSTEM SHALL produce a UTF-8 CSV file with a header row as defined by the template of the report type | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| FR-08 | Retention of 30 days | Must | R1 | WHEN a report is older than 30 days THE SYSTEM SHALL stop serving it at once, with 404 for any later request, and delete its file and metadata within one day | product grilling 2026-12-07 | accepted |
| FR-09 | Reports belong to the consumer that created them | Must | R1 | IF a consumer requests a report created by another consumer THEN THE SYSTEM SHALL return 404 | product grilling 2026-12-07 | accepted |
| FR-10 | OIDC authentication and role-based authorisation | Must | R1 | IF a request to `/v1` carries no valid OIDC bearer token THEN THE SYSTEM SHALL return 401, and IF the token lacks the operation's app role (`Report.Writer` to create, `Report.Reader` to read) THEN THE SYSTEM SHALL return 403 | product grilling 2026-12-07; replaces the per-consumer API keys of SRC-01@v1 §Wymagania (szkic) (GR-AUTH-003); implemented after the core v0.3.0 sync (core US-15, core #303, part 15a), before that the service is not deployed and runs without authentication; afterwards local development uses core's local issuer | accepted |
| FR-11 | XLSX format | Could | R2 | WHEN a request names the format `xlsx` THE SYSTEM SHALL return a valid XLSX file | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| FR-12 | Per-consumer rate limits | Could | R2 | IF a consumer exceeds its request limit THEN THE SYSTEM SHALL return 429 with a `Retry-After` header | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| FR-13 | Bill of materials report type | Should | R2 | WHEN a request names the type `bom` THE SYSTEM SHALL validate its data against the bill-of-materials schema of the contract and render the report | product grilling 2026-12-07; added as a minor contract version when blade-maker starts; SRC-01@v1 §Użytkownicy i problem | accepted |

## Non-functional requirements

| ID | Requirement | MoSCoW | Phase | Acceptance criterion (EARS) | Source | Status |
|---|---|---|---|---|---|---|
| NFR-01 | Performance of report generation | Must | R1 | WHEN a load test creates formula-sheet PDF reports of at most 5 pages THE SYSTEM SHALL answer 95 % of them within 3 s (local load test until hosting exists) | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| NFR-02 | Observability | Must | R1 | WHEN the service handles a request THE SYSTEM SHALL write JSON logs that carry the request's trace id | product grilling 2026-12-07; SRC-01@v1 §Wymagania (szkic) | accepted |
| NFR-03 | Request size limit | Must | R1 | IF a request body is larger than 1 MB THEN THE SYSTEM SHALL return 413 without rendering | product grilling 2026-12-07 | accepted |
| NFR-04 | Fictitious data only | Must | R1 | WHILE the repository is public THE SYSTEM SHALL hold only fictitious data in sources, fixtures, tests and issues | product grilling 2026-12-07; core ADR-0046 | accepted |
| NFR-05 | Versioned contract | Must | R1 | WHEN a change to the contract breaks a consumer THE SYSTEM SHALL serve it under a new major path (`/v2`) recorded by an ADR, while a compatible change raises only the minor version | product grilling 2026-12-07; SRC-01@v1 §Kontrakty z innymi produktami | accepted |
