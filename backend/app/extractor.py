"""PDF metadata extraction — pure transformation from bytes to ExtractedMetadata.

This module is deliberately ignorant of rules and scoring. It pulls the raw
facts; later layers interpret them.
"""

from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any, Optional

import pikepdf
import pypdf

from app.models import ExtractedMetadata

PDF_DATE_RE = re.compile(r"^D:(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?")


def parse_pdf_date(raw: Any) -> tuple[Optional[str], Optional[str]]:
    """Parse a PDF date string (D:YYYYMMDDHHmmSS...) into ISO 8601.

    Returns (iso, raw). `iso` is None when the value is missing or unparseable.
    `raw` is always the original string (or None) so the report can show
    transparently what the file claimed, even if we could not parse it.
    """
    if raw is None:
        return None, None
    raw_str = str(raw).strip()
    if not raw_str:
        return None, None
    m = PDF_DATE_RE.match(raw_str)
    if not m:
        return None, raw_str

    year, month, day, hour, minute, second = m.groups()
    try:
        dt = datetime(
            year=int(year),
            month=int(month) if month else 1,
            day=int(day) if day else 1,
            hour=int(hour) if hour else 0,
            minute=int(minute) if minute else 0,
            second=int(second) if second else 0,
        )
        return dt.isoformat(), raw_str
    except (ValueError, TypeError):
        return None, raw_str


def count_eof_markers(file_bytes: bytes) -> int:
    """A well-formed single-revision PDF has exactly one %%EOF marker.

    Multiple markers indicate incremental updates (appended revisions). This
    is normal for signed/edited PDFs but worth surfacing as a signal.
    """
    return file_bytes.count(b"%%EOF")


def _clean(value: Any) -> Optional[str]:
    """Normalize a metadata value to a non-empty stripped string or None."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _read_xmp(file_bytes: bytes) -> tuple[bool, Optional[dict[str, Any]]]:
    """Best-effort XMP extraction via pikepdf. Failures are silent — XMP is
    optional and parsing edge cases must not crash the report."""
    try:
        with pikepdf.open(io.BytesIO(file_bytes)) as pdf:
            if pdf.Root.get("/Metadata") is None:
                return False, None
            try:
                with pdf.open_metadata() as meta:
                    return True, (dict(meta) if meta else None)
            except Exception:
                # XMP present but unparseable — still flag presence.
                return True, None
    except Exception:
        return False, None


# Local names recognized as XMP create/modify timestamps. pikepdf surfaces
# keys as ``{namespace-uri}localname``; other libraries use ``xmp:CreateDate``.
_XMP_CREATED_LOCALS = {"createdate", "creationdate"}
_XMP_MODIFIED_LOCALS = {"modifydate", "moddate", "metadatadate"}


def _xmp_date_value(xmp: Optional[dict[str, Any]], locals_: set[str]) -> Optional[str]:
    if not xmp:
        return None
    for key, value in xmp.items():
        if not value:
            continue
        local = key.rsplit("}", 1)[-1].split(":")[-1].lower()
        if local not in locals_:
            continue
        if isinstance(value, (list, tuple)) and value:
            return str(value[0]).strip() or None
        return str(value).strip() or None
    return None


def _parse_xmp_date(raw: Any) -> tuple[Optional[str], Optional[str]]:
    """Parse an XMP-style ISO date (``2024-03-15T12:00:00+00:00``) into ISO.

    Returns (iso, raw_string) using the same contract as ``parse_pdf_date``.
    XMP dates are already very close to ISO 8601 — we normalize, but if the
    string is unparseable we still preserve the raw form.
    """
    if raw is None:
        return None, None
    raw_str = str(raw).strip()
    if not raw_str:
        return None, None
    candidate = raw_str.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(candidate).replace(tzinfo=None).isoformat(), raw_str
    except (ValueError, TypeError):
        return None, raw_str


def extract_pdf_metadata(file_bytes: bytes, filename: str) -> ExtractedMetadata:
    """Extract everything the report needs from a PDF byte stream."""

    # Strip any path components from the supplied filename — only the basename
    # should ever surface in the report. Prevents directory-traversal-looking
    # strings from appearing in the UI or the JSON download.
    filename = (filename or "").rsplit("/", 1)[-1].rsplit("\\", 1)[-1] or "upload.pdf"
    file_size = len(file_bytes)

    reader = pypdf.PdfReader(io.BytesIO(file_bytes))

    pdf_version: Optional[str] = None
    header = getattr(reader, "pdf_header", None)
    if header:
        pdf_version = header.replace("%PDF-", "") or None

    encrypted = reader.is_encrypted

    # Metadata and page access can fail on encrypted PDFs — keep going so the
    # report still surfaces the encryption signal and the PDF version.
    info: dict[str, Any] = {}
    try:
        info = reader.metadata or {}
    except Exception:
        info = {}

    page_count: Optional[int] = None
    if not encrypted:
        try:
            page_count = len(reader.pages)
        except Exception:
            page_count = None

    created_iso, created_raw = parse_pdf_date(info.get("/CreationDate"))
    modified_iso, modified_raw = parse_pdf_date(info.get("/ModDate"))

    has_xmp, xmp_dict = _read_xmp(file_bytes)

    # If the Info dictionary did not supply parseable dates, fall back to the
    # XMP equivalents. Common output from print-to-PDF and some conversion
    # tools that populate XMP but leave the Info dict bare.
    if not created_iso and not created_raw:
        xmp_created = _xmp_date_value(xmp_dict, _XMP_CREATED_LOCALS)
        created_iso, created_raw = _parse_xmp_date(xmp_created)
    if not modified_iso and not modified_raw:
        xmp_modified = _xmp_date_value(xmp_dict, _XMP_MODIFIED_LOCALS)
        modified_iso, modified_raw = _parse_xmp_date(xmp_modified)

    return ExtractedMetadata(
        file_name=filename,
        file_size_bytes=file_size,
        pdf_version=pdf_version,
        created_date=created_iso,
        created_date_raw=created_raw,
        modified_date=modified_iso,
        modified_date_raw=modified_raw,
        author=_clean(info.get("/Author")),
        creator=_clean(info.get("/Creator")),
        producer=_clean(info.get("/Producer")),
        title=_clean(info.get("/Title")),
        subject=_clean(info.get("/Subject")),
        keywords=_clean(info.get("/Keywords")),
        page_count=page_count,
        encrypted=encrypted,
        has_xmp=has_xmp,
        has_incremental_updates=count_eof_markers(file_bytes) > 1,
        xmp_metadata=xmp_dict,
    )
