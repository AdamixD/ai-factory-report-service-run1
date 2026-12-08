"""HTML to PDF with WeasyPrint (ADR-0001): the only module that imports it (import-linter).

WeasyPrint loads Pango, HarfBuzz and fontconfig when it is imported, so the import waits for
the first PDF; the application starts without the libraries (research R9 of spec 007).
"""

from __future__ import annotations


def html_to_pdf(html: str) -> bytes:
    from weasyprint import HTML  # lazy: the system libraries load on the first PDF

    pdf = HTML(string=html).write_pdf()
    if not isinstance(pdf, bytes):
        raise TypeError("WeasyPrint returned no PDF")
    return pdf
