"""Test fixtures.

PDFs are built in memory by `pikepdf` rather than committed as binary files.
This keeps the repo clean and makes the metadata-under-test self-documenting:
the fixture call shows exactly what's in the PDF.
"""

from __future__ import annotations

from io import BytesIO
from typing import Any, Callable

import pikepdf
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models import ExtractedMetadata


def _build_pdf(
    info: dict[str, Any] | None = None,
    xmp: dict[str, str] | None = None,
    pages: int = 1,
) -> bytes:
    pdf = pikepdf.Pdf.new()
    for _ in range(pages):
        pdf.add_blank_page(page_size=(612, 792))

    # XMP must be written first; setting docinfo afterwards wins where they
    # overlap. ``update_docinfo=False`` keeps the XMP/Info layers independent.
    if xmp:
        with pdf.open_metadata(
            set_pikepdf_as_editor=False, update_docinfo=False
        ) as meta:
            for k, v in xmp.items():
                meta[k] = v

    if info:
        for key, value in info.items():
            pdf.docinfo[pikepdf.Name(key)] = pikepdf.String(value)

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
        info: dict[str, Any] | None = None,
        xmp: dict[str, str] | None = None,
        pages: int = 1,
    ) -> bytes:
        return _build_pdf(info=info, xmp=xmp, pages=pages)

    return _factory


@pytest.fixture
def make_pdf_with_incremental(make_pdf) -> Callable[..., bytes]:
    """Produces a PDF with at least two ``%%EOF`` markers by concatenating
    two consecutive saves of the same Pdf object."""

    def _factory(info: dict[str, Any] | None = None) -> bytes:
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
        return first + b"\n" + second

    return _factory


@pytest.fixture
def make_meta() -> Callable[..., ExtractedMetadata]:
    """Build an ``ExtractedMetadata`` with minimal required fields, taking
    overrides as keyword arguments. Shared by every rule-level test."""

    def _factory(**kwargs: Any) -> ExtractedMetadata:
        base: dict[str, Any] = {"file_name": "x.pdf", "file_size_bytes": 100}
        base.update(kwargs)
        return ExtractedMetadata(**base)

    return _factory


@pytest.fixture
async def http_client() -> AsyncClient:
    """In-process FastAPI test client. No live server needed."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
