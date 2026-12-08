# Data model: Report API v1 for the formula sheet

The stored model is the product's logical model, `docs/data-model.md` (table `report`), with
its generated DDL `docs/generated/schema.sql`; this feature adds no table or column after it.

## Stored: report

| Field | From | Rule |
|---|---|---|
| id | `uuid4()` in the service | random, not guessable (BR-01) |
| consumer_id | `Settings.consumer_id`, `local-dev` | until US-05 (BR-08) |
| report_type, report_format | the request | a pair with a template (BR-04, vector `report-type-format`) |
| template_version | the template registry | semantic version, never changed (BR-02, BR-06) |
| content | the rendered file, base64 | until core #309 |
| content_size | bytes of the file before encoding | > 0 |
| created_at, expires_at | the service clock | expires_at = created_at + 30 days (BR-03) |

State is computed: available while now < expires_at; otherwise every read answers 404
(BR-07). The purge is US-04.

## Not stored: the request

`ReportRequest` = `FormulaSheetReportRequest` {type `formula-sheet`, format `pdf`|`csv`, data
`FormulaSheet`} – the shape of `contracts/openapi.yaml`; the data are rendered and dropped.
