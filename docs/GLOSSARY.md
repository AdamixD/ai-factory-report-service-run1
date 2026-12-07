# Glossary – report-service

| Term | Meaning | Source terms |
|---|---|---|
| bill of materials | A report type for blade-maker listing the parts of a configured machine; planned, not in contract v1. | BOM maszynki (SRC-01@v1) |
| consumer | An AI Factory product that requests reports through the API, identified by the OIDC client of its token (`client_id`); before authentication is enforced (US-05), the fixed consumer `local-dev`. | konsument (SRC-01@v1) |
| contract | The OpenAPI document `contracts/openapi.yaml` that this product owns and consumers pin by version. | kontrakt OpenAPI właściciela (SRC-01@v1) |
| formula sheet | A report type for formula-maker: the composition of one formula version as phases and raw materials with their shares. | karta receptury (SRC-01@v1) |
| report | One generated document of a report type in one format, created for one consumer from the data it sent, kept until its retention period ends. | raport (SRC-01@v1) |
| report format | The file format of a report: `pdf` or `csv` (`xlsx` planned). | PDF / CSV, format XLSX (SRC-01@v1) |
| report type | The kind of report, which fixes the shape of the input data and the templates, for example `formula-sheet`. | typ (SRC-01@v1) |
| retention period | How long a report stays retrievable after it is created: 30 days; then it is deleted. | retencja (SRC-01@v1) |
| template | The layout that renders the data of one report type into one report format, kept in this repository. | szablon (SRC-01@v1) |
| template version | One published state of a template; a report records the version that rendered it. | wersja szablonu (SRC-01@v1) |
