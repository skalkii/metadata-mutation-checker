"""Tests for the extractor module.

Covers both the small helpers (parse_pdf_date, count_eof_markers) and the
end-to-end PDF -> ExtractedMetadata transformation.
"""

from __future__ import annotations

import pytest

from app.extractor import (
    count_eof_markers,
    extract_pdf_metadata,
    parse_pdf_date,
)


# ---------------------------------------------------------------------------
# parse_pdf_date — table-driven
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "raw,expect_iso,expect_raw",
    [
        ("D:20240315120000Z", "2024-03-15T12:00:00", "D:20240315120000Z"),
        ("D:20240315120000+05'00'", "2024-03-15T12:00:00", "D:20240315120000+05'00'"),
        ("D:2024", "2024-01-01T00:00:00", "D:2024"),
        ("D:202403", "2024-03-01T00:00:00", "D:202403"),
        ("D:abcdef", None, "D:abcdef"),
        ("", None, None),
        (None, None, None),
        ("not a date at all", None, "not a date at all"),
        ("D:20241332000000", None, "D:20241332000000"),  # invalid month
    ],
)
def test_parse_pdf_date(raw, expect_iso, expect_raw):
    iso, raw_out = parse_pdf_date(raw)
    assert iso == expect_iso
    assert raw_out == expect_raw


def test_parse_pdf_date_never_raises():
    # A wide spread of weird inputs — the parser must remain quiet.
    weird_inputs = [object(), 12345, [], {}, "D:99999999999999"]
    for w in weird_inputs:
        iso, raw_out = parse_pdf_date(w)
        # We accept either None+None or None+stringified — only "no exception"
        # is contractual here.
        assert iso is None or isinstance(iso, str)


# ---------------------------------------------------------------------------
# count_eof_markers
# ---------------------------------------------------------------------------

def test_count_eof_markers_simple():
    assert count_eof_markers(b"hello %%EOF goodbye") == 1
    assert count_eof_markers(b"%%EOF first %%EOF second") == 2
    assert count_eof_markers(b"no marker at all") == 0


# ---------------------------------------------------------------------------
# extract_pdf_metadata — full extractor through the make_pdf fixture
# ---------------------------------------------------------------------------

def test_extract_minimal_pdf(make_pdf):
    pdf_bytes = make_pdf()
    meta = extract_pdf_metadata(pdf_bytes, "minimal.pdf")
    assert meta.file_name == "minimal.pdf"
    assert meta.file_size_bytes == len(pdf_bytes)
    assert meta.file_type == "application/pdf"
    assert meta.page_count == 1
    assert meta.encrypted is False
    assert meta.author is None
    assert meta.has_incremental_updates is False


def test_extract_author_and_creator(make_pdf):
    pdf_bytes = make_pdf(info={"/Author": "Jane Doe", "/Creator": "Microsoft Word"})
    meta = extract_pdf_metadata(pdf_bytes, "x.pdf")
    assert meta.author == "Jane Doe"
    assert meta.creator == "Microsoft Word"


def test_extract_dates(make_pdf):
    pdf_bytes = make_pdf(
        info={
            "/CreationDate": "D:20240101120000",
            "/ModDate": "D:20240315120000",
        }
    )
    meta = extract_pdf_metadata(pdf_bytes, "x.pdf")
    assert meta.created_date == "2024-01-01T12:00:00"
    assert meta.modified_date == "2024-03-15T12:00:00"
    assert meta.created_date_raw == "D:20240101120000"


def test_extract_malformed_date_keeps_raw(make_pdf):
    pdf_bytes = make_pdf(info={"/ModDate": "totally not a date"})
    meta = extract_pdf_metadata(pdf_bytes, "x.pdf")
    assert meta.modified_date is None
    assert meta.modified_date_raw == "totally not a date"


def test_extract_pdf_version_populated(make_pdf):
    pdf_bytes = make_pdf()
    meta = extract_pdf_metadata(pdf_bytes, "x.pdf")
    # pikepdf produces a real version like "1.4" — we just want it set.
    assert meta.pdf_version is not None
    assert meta.pdf_version[0].isdigit()


def test_extract_incremental_updates_flag(make_pdf_with_incremental):
    pdf_bytes = make_pdf_with_incremental(info={"/Author": "A"})
    meta = extract_pdf_metadata(pdf_bytes, "x.pdf")
    assert meta.has_incremental_updates is True


def test_extract_falls_back_to_xmp_dates_when_info_dict_missing(make_pdf):
    """Some tools (print-to-PDF, conversion workflows) populate XMP dates but
    leave the Info dict empty. The extractor should surface those dates."""
    pdf_bytes = make_pdf(
        xmp={"xmp:CreateDate": "2024-03-15T12:00:00", "xmp:ModifyDate": "2024-04-01T08:30:00"},
    )
    meta = extract_pdf_metadata(pdf_bytes, "x.pdf")
    assert meta.created_date == "2024-03-15T12:00:00"
    assert meta.modified_date == "2024-04-01T08:30:00"


def test_extract_strips_path_components_from_filename():
    """Defensive: a filename containing path separators should be reduced to
    its basename before being placed in the report."""
    # Use the smallest valid PDF byte-skeleton: pikepdf-built blank.
    import pikepdf
    from io import BytesIO

    pdf = pikepdf.Pdf.new()
    pdf.add_blank_page(page_size=(612, 792))
    buf = BytesIO()
    pdf.save(buf)
    meta = extract_pdf_metadata(buf.getvalue(), "../../etc/passwd.pdf")
    assert meta.file_name == "passwd.pdf"
