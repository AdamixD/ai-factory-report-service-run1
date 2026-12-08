---
status: accepted
date: 2026-12-07
decision-date: 2026-12-07
deciders: AdamixD
supersedes:
superseded-by:
---
# ADR-0001 Render PDF reports from HTML templates with WeasyPrint

## Context and Problem Statement
Report types are rendered from templates owned by the service team and kept in this
repository (FR-04); PDF is a release 1 format (FR-06) with a p95 under 3 s for a report of at
most 5 pages (NFR-01). The `fastapi` stack of ai-factory-core v0.2.0 brings no PDF library.
Which engine renders PDF reports?

## Decision Drivers
- Templates as HTML and CSS with Jinja2, reviewable in pull requests.
- A small, reproducible container image (core US-26 builds the production image).
- A licence that fits a public repository.

## Considered Options
1. WeasyPrint (HTML and CSS to PDF, Python)
2. Headless Chromium (Playwright or similar)
3. ReportLab (programmatic PDF)

## Decision Outcome
Chosen option: "1. WeasyPrint", because it renders the same Jinja2 HTML templates in-process
with a far smaller image than a browser.

WeasyPrint (BSD-3-Clause) renders the HTML output of the report type's Jinja2 template. The
image needs its system libraries (Pango, HarfBuzz, fontconfig and fonts); they are recorded
for core US-26 in `core-observations.md`.

### Consequences
- Good: one template language for every format; pure Python API; no browser process.
- Bad: system libraries in the image; CSS support is that of WeasyPrint, not of a browser
  (no JavaScript).

### Confirmation
A test renders a formula sheet to PDF in CI; the load test of NFR-01 measures it.

## Pros and Cons of the Options
### 1. WeasyPrint
- Good: HTML and CSS templates; in-process; permissive licence.
- Bad: native dependencies; paged-media CSS only.
### 2. Headless Chromium
- Good: full browser rendering.
- Bad: a large image, a browser process per render, slower start.
### 3. ReportLab
- Good: no native dependencies beyond Python wheels.
- Bad: layouts written in code, not templates; a second template model next to CSV.

## More Information
- Related: FR-04, FR-06, NFR-01; product grilling 2026-12-07.
