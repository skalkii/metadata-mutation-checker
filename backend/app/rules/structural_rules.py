"""Structural metadata rules — file layout, XMP vs Info dictionary divergence,
encryption flags. These look at the PDF as a container rather than at the
data inside."""

from __future__ import annotations

from typing import Callable, Optional

from app.models import ExtractedMetadata, Finding, Severity

CATEGORY = "structural"


def struct_incremental_updates(meta: ExtractedMetadata) -> Optional[Finding]:
    if not meta.has_incremental_updates:
        return None
    return Finding(
        rule_id="STRUCT_INCREMENTAL_UPDATES",
        title="Document contains multiple revisions (incremental updates)",
        severity=Severity.MEDIUM,
        confidence=0.7,
        explanation=(
            "The file contains more than one revision region, which the PDF "
            "specification calls an 'incremental update'. This is expected for "
            "signed documents and for files edited with certain tools, but it "
            "also means the document has been modified after its original save. "
            "Review the document's source if its integrity matters to the process."
        ),
        simple_explanation=(
            "The document has been saved more than once and contains multiple "
            "versions stacked together inside the file. This is common for "
            "signed forms, but it does mean the document was changed after its "
            "first save."
        ),
        category=CATEGORY,
    )


_AUTHOR_LOCAL_NAMES = {"creator", "author"}


def _xmp_author_value(meta: ExtractedMetadata) -> Optional[str]:
    """Extract the author string from XMP regardless of namespace form.

    pikepdf returns keys in the expanded ``{namespace-uri}localname`` form
    (e.g. ``{http://purl.org/dc/elements/1.1/}creator``). Other libraries may
    surface the prefixed form (``dc:creator``). We accept both."""
    if not meta.xmp_metadata:
        return None
    for key, value in meta.xmp_metadata.items():
        if not value:
            continue
        local = key.rsplit("}", 1)[-1].split(":")[-1].lower()
        if local not in _AUTHOR_LOCAL_NAMES:
            continue
        if isinstance(value, (list, tuple)) and value:
            return str(value[0]).strip() or None
        return str(value).strip() or None
    return None


def struct_xmp_info_author_mismatch(meta: ExtractedMetadata) -> Optional[Finding]:
    info_author = meta.author
    xmp_author = _xmp_author_value(meta)
    if not info_author or not xmp_author:
        return None
    if info_author.strip().lower() == xmp_author.strip().lower():
        return None
    return Finding(
        rule_id="STRUCT_XMP_INFO_AUTHOR_MISMATCH",
        title="Author differs between Info dictionary and XMP metadata",
        severity=Severity.LOW,
        confidence=0.5,
        explanation=(
            f"The Info-dictionary Author ('{info_author}') does not match the "
            f"XMP Author ('{xmp_author}'). PDFs normally keep these in sync; a "
            "mismatch can occur when one of them is updated by a tool that does "
            "not refresh both, and is a contextual signal worth reviewing."
        ),
        simple_explanation=(
            f"The author name is recorded differently in two places inside the "
            f"document ('{info_author}' vs '{xmp_author}'). These usually match."
        ),
        category=CATEGORY,
    )


def struct_encrypted(meta: ExtractedMetadata) -> Optional[Finding]:
    if not meta.encrypted:
        return None
    return Finding(
        rule_id="STRUCT_ENCRYPTED",
        title="Document is encrypted",
        severity=Severity.LOW,
        confidence=0.3,
        explanation=(
            "The document is encrypted. This limits the depth of metadata that "
            "can be examined and is informational rather than indicative of "
            "modification."
        ),
        simple_explanation=(
            "The document is password-protected. We can only see limited "
            "information about how it was made."
        ),
        category=CATEGORY,
    )


RULES: list[Callable[[ExtractedMetadata], Optional[Finding]]] = [
    struct_incremental_updates,
    struct_xmp_info_author_mismatch,
    struct_encrypted,
]
