"""The formula sheet as CSV (FR-07): UTF-8, a header row, one row per formula line."""

from __future__ import annotations

import csv
import io
from decimal import Decimal

from app.reports.schemas import FormulaSheet

HEADER = (
    "formula_number",
    "version_number",
    "batch_size_g",
    "phase",
    "phase_description",
    "raw_material_code",
    "trade_name",
    "inci_names",
    "share_percent",
    "qs",
    "mass_g",
)
# A spreadsheet runs a cell that starts with one of these as a formula (CSV injection).
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def cell(value: object) -> str:
    text = format(value, "f") if isinstance(value, Decimal) else str(value)
    return f"'{text}" if text.startswith(FORMULA_START) else text


def formula_sheet_csv(sheet: FormulaSheet) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(HEADER)
    for phase in sheet.phases:
        for line in phase.lines:
            writer.writerow(
                cell(value)
                for value in (
                    sheet.formula_number,
                    sheet.version_number,
                    sheet.batch_size,
                    phase.letter,
                    phase.description,
                    line.raw_material_code,
                    line.trade_name,
                    "; ".join(line.inci_names),
                    line.share,
                    "true" if line.qs else "false",
                    line.mass,
                )
            )
    return buffer.getvalue().encode("utf-8")
