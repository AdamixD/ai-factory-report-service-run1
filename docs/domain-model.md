# Domain model (conceptual) – report-service

The business concepts of report-service and how they relate, independent of storage.
Terms and definitions: `docs/GLOSSARY.md`. Derived from product grilling
(2026-12-07) and SRC-01@v1.

```mermaid
erDiagram
  CONSUMER ||--o{ REPORT : requests
  REPORT_TYPE ||--o{ REPORT : classifies
  REPORT_TYPE ||--|{ TEMPLATE : "is rendered by"
  TEMPLATE ||--|{ TEMPLATE_VERSION : has
  TEMPLATE_VERSION ||--o{ REPORT : renders
```

## Concepts

| Concept | Definition | System of record | Stored by this product | Lifecycle |
|---|---|---|---|---|
| consumer | An AI Factory product that requests reports, identified by the OIDC client of its token. | identity provider (OIDC) | no, referenced by `client_id` | – |
| report type | The kind of report, which fixes the input data and the templates (`formula-sheet`; `bom` planned). | report-service (contract) | yes, in the contract and code | – |
| template | The layout that renders one report type into one report format. | report-service (repository) | yes, as files in the repository | – |
| template version | One published state of a template; it changes only through a merged pull request. | report-service (repository) | yes, as the release it ships in | – |
| report | One generated document in one format, with the data it was made from, its creator and its expiry. | report-service | yes | [report](#report) |

## Relationships

| From | Phrase (from → to) | To | Phrase (to → from) | To per from | From per to | Origin |
|---|---|---|---|---|---|---|
| consumer | requests | report | is requested by | 0..n | 1 | FR-01, FR-09 |
| report type | classifies | report | is of | 0..n | 1 | FR-01, FR-05 |
| report type | is rendered by | template | renders | 1..n | 1 | FR-04 |
| template | has | template version | is a version of | 1..n | 1 | FR-04 |
| template version | renders | report | is rendered by | 0..n | 1 | FR-04 |

Read a row as: each consumer requests 0..n reports; each report is requested by 1 consumer.

## Business rules

| ID | Rule | Origin |
|---|---|---|
| BR-01 | A report is readable only by the consumer that created it; to any other consumer it does not exist. | FR-09 |
| BR-02 | A report keeps the template version that rendered it; a later template version never changes an existing report. | FR-04 |
| BR-03 | A report expires 30 days after its creation and is then deleted with its data. | FR-08 |
| BR-04 | Each report type has one template per report format it supports. | FR-04, FR-06, FR-07 |
| BR-05 | Templates are owned by the service team; consumers request template changes through issues. | product grilling 2026-12-07 |

## Lifecycles

### report

```mermaid
stateDiagram-v2
  [*] --> available : rendered and stored
  available --> deleted : 30 days after creation
  deleted --> [*]
```

A request whose data are invalid or whose rendering fails creates no report.
