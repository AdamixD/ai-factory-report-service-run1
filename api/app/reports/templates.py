"""The templates of each report type and format, with their semantic versions (FR-04, BR-02).

A template changes only with its version: a report records the version that rendered it and
never changes afterwards (BR-06). The HTML templates live in `app/reports/templates/`.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from jinja2 import Environment, PackageLoader, StrictUndefined

from app.reports.csv_render import formula_sheet_csv
from app.reports.pdf import html_to_pdf
from app.reports.schemas import FormulaSheet, ReportFormat, ReportType

ENVIRONMENT = Environment(
    loader=PackageLoader("app.reports", "templates"), autoescape=True, undefined=StrictUndefined
)
ENVIRONMENT.filters["decimal"] = lambda value: format(value, "f") if isinstance(value, Decimal) else value
ENVIRONMENT.filters["moment"] = lambda value: (
    value.isoformat(timespec="minutes") if isinstance(value, datetime.datetime) else value
)


@dataclass(frozen=True)
class Template:
    version: str
    media_type: str
    render: Callable[[FormulaSheet], bytes]


def formula_sheet_pdf(sheet: FormulaSheet) -> bytes:
    html = ENVIRONMENT.get_template("formula-sheet.html.j2").render(sheet=sheet)
    return html_to_pdf(html)


TEMPLATES: dict[tuple[ReportType, ReportFormat], Template] = {
    (ReportType.FORMULA_SHEET, ReportFormat.PDF): Template("1.0.0", "application/pdf", formula_sheet_pdf),
    (ReportType.FORMULA_SHEET, ReportFormat.CSV): Template("1.0.0", "text/csv", formula_sheet_csv),
}
