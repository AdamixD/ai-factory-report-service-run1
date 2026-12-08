"""Rendering of the formula sheet templates (FR-06, FR-07, ADR-0001); no database."""

from __future__ import annotations

import csv
import io
import time

from app.reports.csv_render import HEADER
from app.reports.schemas import FormulaSheet, ReportFormat, ReportType
from app.reports.templates import TEMPLATES
from tests.reports_sample import SHEET

SAMPLE = FormulaSheet.model_validate(SHEET)


def test_every_template_has_a_semantic_version() -> None:
    assert set(TEMPLATES) == {(ReportType.FORMULA_SHEET, f) for f in ReportFormat}
    assert all(t.version == "1.0.0" for t in TEMPLATES.values())


def test_the_pdf_is_a_pdf() -> None:
    pdf = TEMPLATES[ReportType.FORMULA_SHEET, ReportFormat.PDF].render(SAMPLE)
    assert pdf.startswith(b"%PDF-")


def test_one_pdf_renders_within_the_nfr_01_bound() -> None:
    TEMPLATES[ReportType.FORMULA_SHEET, ReportFormat.PDF].render(SAMPLE)  # warm: fonts, imports
    started = time.perf_counter()
    TEMPLATES[ReportType.FORMULA_SHEET, ReportFormat.PDF].render(SAMPLE)
    assert time.perf_counter() - started < 3.0


def test_the_csv_is_utf8_with_a_header_and_one_row_per_line() -> None:
    content = TEMPLATES[ReportType.FORMULA_SHEET, ReportFormat.CSV].render(SAMPLE).decode("utf-8")
    rows = list(csv.reader(io.StringIO(content)))
    assert tuple(rows[0]) == HEADER
    assert len(rows) == 1 + 3
    first = dict(zip(HEADER, rows[1], strict=True))
    assert first["share_percent"] == "79.500"
    assert first["mass_g"] == "795.0"
    assert first["qs"] == "true"
    assert first["trade_name"] == "Woda demineralizowana"
    assert dict(zip(HEADER, rows[3], strict=True))["inci_names"] == "Cetearyl Alcohol; Ceteareth-20"


def test_a_superseded_version_renders_in_both_formats() -> None:
    sheet = FormulaSheet.model_validate(
        {**SHEET, "supersededBy": {"versionNumber": 4, "approvedAt": "2026-12-05T08:00:00Z"}}
    )
    for report_format in ReportFormat:
        assert TEMPLATES[ReportType.FORMULA_SHEET, report_format].render(sheet)


def test_a_cell_that_starts_like_a_formula_is_neutralised() -> None:
    content = TEMPLATES[ReportType.FORMULA_SHEET, ReportFormat.CSV].render(SAMPLE).decode("utf-8")
    rows = list(csv.reader(io.StringIO(content)))
    assert dict(zip(HEADER, rows[2], strict=True))["trade_name"] == "'=Gliceryna 99,5%"
