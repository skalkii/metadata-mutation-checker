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


def extract_pdf_metadata(file_bytes: bytes, filename: str) -> ExtractedMetadata:
    """Extract everything the report needs from a PDF byte stream."""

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
