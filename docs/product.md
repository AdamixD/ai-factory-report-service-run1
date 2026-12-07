# Product – report-service

## North Star
Every AI Factory product gets a finished, versioned report (PDF or CSV) through one API,
without reporting code of its own (SRC-01@v1 §North Star). Measures: p95 generation time,
share of requests without an error, number of consumers.

## Users and problem
The consumers are AI Factory products: formula-maker (the formula sheet) now and
blade-maker (the bill of materials) later. Both need the same reporting mechanics; this
service owns them once (SRC-01@v1 §Użytkownicy i problem).

## Scope of release 1 (R1)
- Contract v1 (`contracts/openapi.yaml`), owned by this product and pinned by consumers:
  create a report, fetch its file, fetch its metadata (FR-01–FR-03, NFR-05).
- Report type `formula-sheet` in PDF and CSV (FR-05–FR-07); templates kept in this
  repository and owned by the service team (FR-04).
- Synchronous generation; reports stored in PostgreSQL for 30 days (FR-08).
- OIDC client credentials with the app roles `Report.Writer` and `Report.Reader`; each
  report belongs to the consumer that created it (FR-09, FR-10). No API keys (core
  GR-AUTH-003).

## Out of scope for R1
- Asynchronous generation (planned change request, contract v2), the completion webhook
  (planned change request, minor version), XLSX (FR-11), rate limits (FR-12), the `bom`
  type (FR-13).
- PDF signatures and watermarks.
- Hosting: no deployment before the core v0.3.0 sync; the target is Azure; core US-26 decides the service
  (Container Apps or App Service) once a subscription exists.

## Visibility
Public pilot repository (core ADR-0046): fictitious data only (NFR-04).

## Requirements and plan
`docs/requirements/requirements.md`, `docs/roadmap.md`, `docs/GLOSSARY.md`,
`docs/domain-model.md`.
