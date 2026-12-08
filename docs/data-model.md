# Data model – report-service

The logical relational model of what report-service stores. Derived from
`docs/domain-model.md`, the register `docs/requirements/requirements.md` and the feature
grilling of US-01 (`specs/007-contract-v1/spec.md`, 2026-12-07). Terms: `docs/GLOSSARY.md`.
The consumer is owned by the identity provider and referenced by its `client_id`; report
types, report formats, templates and template versions live in the contract and the
repository, not in tables.

```mermaid
erDiagram
  REPORT
```

## report
**Report** – One generated document of a report type in one format, created for one consumer from the data it sent, kept until its retention period ends.
Concept: report · System of record: report-service

| Column | Type | Null | Key | Constraint | Class | Meaning | Origin |
|---|---|---|---|---|---|---|---|
| id | uuid | no | PK | – | – | Identifier of the report, random and not guessable. | – |
| consumer_id | text | no | – | length 1..200, rule: the report is readable only by this consumer (BR-01); `local-dev` until authentication is enforced (BR-08) | – | The OIDC `client_id` of the consumer that created the report; owned by the identity provider. | GLOSSARY consumer; identity provider (OIDC); FR-09; BR-01; BR-08 |
| report_type | enum(formula-sheet) | no | – | rule: a type with a template for the report format (BR-04) | – | The report type that fixes the input data and the templates. | GLOSSARY report type; FR-05; BR-04 |
| report_format | enum(pdf, csv) | no | – | – | – | The file format of the report. | GLOSSARY report format; FR-06; FR-07 |
| template_version | text | no | – | pattern ^[0-9]+\.[0-9]+\.[0-9]+$, rule: a version of the template of the report's own type and format, never changed afterwards (BR-02, BR-06) | – | The semantic version of the template that rendered the report; the service team owns the templates (BR-05). | GLOSSARY template version; FR-04; BR-02; BR-05; BR-06 |
| content | text | no | – | rule: base64 of the file until core offers a binary type (AdamixD/ai-factory-core#309) | personal | The rendered file, encoded as base64; it names the people who approved the formula and decided its deviations. | FR-01; FR-02 |
| content_size | integer | no | – | > 0 | – | The size of the rendered file in bytes, before encoding. | FR-02 |
| created_at | timestamp | no | – | – | – | When the report was rendered and stored. | – |
| expires_at | timestamp | no | – | check: expires_at > created_at, rule: 30 days after created_at; from then on the report is not served and the daily purge deletes it (BR-03, BR-07) | – | When the retention period of the report ends. | GLOSSARY retention period; FR-08; BR-03; BR-07 |

## Computed values

### report_state
The state of a report in its lifecycle (`docs/domain-model.md`, report), computed on
request and not stored: `available` while the current time is before `expires_at`,
`expired` from then until the daily purge deletes the row; `deleted` is the absence of the
row. A stored status would need a job to flip it at expiry and could disagree with
`expires_at`.

Computed from: `report.expires_at` and the current time.

| Field | Type | Null | Constraint | Origin |
|---|---|---|---|---|
| report_id | uuid | no | – | FR-08 |
| state | enum(available, expired) | no | – | BR-03; BR-07 |
