"""Test fixtures.

PDFs are built in memory by `pikepdf` rather than committed as binary files.
This keeps the repo clean and makes the metadata-under-test self-documenting:
the fixture call shows exactly what's in the PDF.
"""

from __future__ import annotations

from io import BytesIO
from typing import Any, Callable, Optional

import pikepdf
import pytest


def _build_pdf(
    info: Optional[dict[str, Any]] = None,
    xmp: Optional[dict[str, str]] = None,
    pages: int = 1,
) -> bytes:
    pdf = pikepdf.Pdf.new()
    for _ in range(pages):
        pdf.add_blank_page(page_size=(612, 792))

    if info:
        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            # pikepdf's metadata API expects DC / XMP-style keys; for
            # the Info dictionary we set entries directly below.
            if xmp:
                for k, v in xmp.items():
                    meta[k] = v

        # Write to the Info dictionary directly — pikepdf exposes
        # docinfo, and direct trailer access keeps the test data
        # unambiguous (no XMP/Info syncing surprises).
        with pdf.open_metadata(set_pikepdf_as_editor=False) as _:
            pass
        for key, value in info.items():
            pdf.docinfo[pikepdf.Name(key)] = pikepdf.String(value)
    elif xmp:
        with pdf.open_metadata(set_pikepdf_as_editor=False) as meta:
            for k, v in xmp.items():
                meta[k] = v

    buf = BytesIO()
    pdf.save(buf)
    return buf.getvalue()


@pytest.fixture
def make_pdf() -> Callable[..., bytes]:
    """Factory: ``make_pdf(info={"/Author": "Jane"}, xmp={"dc:creator": "Jane"})``.

    `info` keys must use the PDF Info-dictionary form ("/Author", "/Creator",
    "/Producer", "/Title", "/CreationDate", "/ModDate", ...).
    """

    def _factory(
        info: Optional[dict[str, Any]] = None,
        xmp: Optional[dict[str, str]] = None,
        pages: int = 1,
    ) -> bytes:
        return _build_pdf(info=info, xmp=xmp, pages=pages)

    return _factory


@pytest.fixture
def make_pdf_with_incremental(make_pdf) -> Callable[..., bytes]:
    """Produces a PDF with at least two ``%%EOF`` markers by appending an
    incremental update region after the base file."""

    def _factory(info: Optional[dict[str, Any]] = None) -> bytes:
        # Two consecutive saves of the same Pdf object produce two %%EOF
        # markers concatenated — pypdf parses the result by scanning back
        # to the last valid xref, so the resulting bytes remain readable
        # while still triggering our incremental-update heuristic.
        pdf = pikepdf.Pdf.new()
        pdf.add_blank_page(page_size=(612, 792))
        if info:
            for k, v in info.items():
                pdf.docinfo[pikepdf.Name(k)] = pikepdf.String(v)
        buf = BytesIO()
        pdf.save(buf)
        first = buf.getvalue()
        buf2 = BytesIO()
        pdf.save(buf2)
        second = buf2.getvalue()
        # Concatenate: the first save's content + a fresh save. pypdf
        # recovers the trailing one. Two %%EOF markers result.
        return first + b"\n" + second

    return _factory
