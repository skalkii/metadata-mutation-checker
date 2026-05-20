"""Structural metadata rules — file layout, XMP vs Info dictionary divergence,
encryption flags. These look at the PDF as a container rather than at the
data inside."""

from __future__ import annotations

from app.models import ExtractedMetadata, Finding, RuleFn, Severity
from app.xmp_utils import xmp_first_value, xmp_local_name

CATEGORY = "structural"


def struct_incremental_updates(meta: ExtractedMetadata) -> Finding | None:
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


def _xmp_author_value(meta: ExtractedMetadata) -> str | None:
    """Extract the author string from XMP regardless of namespace form."""
    if not meta.xmp_metadata:
        return None
    for key, value in meta.xmp_metadata.items():
        if xmp_local_name(key) in _AUTHOR_LOCAL_NAMES:
            text = xmp_first_value(value)
            if text:
                return text
    return None


def struct_xmp_info_author_mismatch(meta: ExtractedMetadata) -> Finding | None:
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


def struct_encrypted(meta: ExtractedMetadata) -> Finding | None:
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


RULES: list[RuleFn] = [
    struct_incremental_updates,
    struct_xmp_info_author_mismatch,
    struct_encrypted,
]
