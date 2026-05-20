"""Date-based metadata rules.

Each rule is a small pure function: ExtractedMetadata -> Finding | None.
The engine iterates `RULES` to keep this module easily extensible (OCP).
Explanations are deliberately hedged — these are signals, not verdicts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable, Optional

from app.models import ExtractedMetadata, Finding, Severity

CATEGORY = "date"


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def date_modified_without_created(meta: ExtractedMetadata) -> Optional[Finding]:
    if meta.modified_date and not meta.created_date and not meta.created_date_raw:
        return Finding(
            rule_id="DATE_MODIFIED_NO_CREATED",
            title="Modification date present without a creation date",
            severity=Severity.MEDIUM,
            confidence=0.7,
            explanation=(
                "The document records a modification date but no creation date. "
                "Most authoring tools set both timestamps, so this pattern is unusual "
                "and may indicate that the original creation metadata was removed."
            ),
            simple_explanation=(
                "The file has an edit date but no creation date. Most documents "
                "record both, so the missing one is worth a quick check."
            ),
            category=CATEGORY,
        )
    return None


def date_modified_before_created(meta: ExtractedMetadata) -> Optional[Finding]:
    created = _parse_iso(meta.created_date)
    modified = _parse_iso(meta.modified_date)
    if created and modified and modified < created:
        return Finding(
            rule_id="DATE_MODIFIED_BEFORE_CREATED",
            title="Modification date is earlier than creation date",
            severity=Severity.HIGH,
            confidence=0.85,
            explanation=(
                "The recorded modification date is earlier than the creation date. "
                "This is an unusual pattern that typically should not occur and may "
                "indicate that one or both timestamps were altered, though it can "
                "occasionally result from system clock issues or metadata-handling "
                "bugs in conversion tools."
            ),
            simple_explanation=(
                "The document says it was edited before it was created. That order "
                "should not happen normally — it may be a clock issue or the dates "
                "may have been changed."
            ),
            category=CATEGORY,
        )
    return None


def date_modified_much_later(meta: ExtractedMetadata) -> Optional[Finding]:
    created = _parse_iso(meta.created_date)
    modified = _parse_iso(meta.modified_date)
    if not (created and modified):
        return None
    if (modified - created).days > 365:
        return Finding(
            rule_id="DATE_MODIFIED_MUCH_LATER",
            title="Modification recorded long after creation",
            severity=Severity.LOW,
            confidence=0.4,
            explanation=(
                "The document was modified more than a year after it was created. "
                "This is common for long-lived documents (templates, forms, contracts "
                "edited over time) and on its own is a weak signal."
            ),
            simple_explanation=(
                "The document was edited more than a year after it was made. This "
                "is common for templates and forms that get reused."
            ),
            category=CATEGORY,
        )
    return None


def date_format_invalid(meta: ExtractedMetadata) -> Optional[Finding]:
    # If the raw date is present but the ISO form is None, parsing failed.
    failed = []
    if meta.created_date_raw and not meta.created_date:
        failed.append("creation")
    if meta.modified_date_raw and not meta.modified_date:
        failed.append("modification")
    if not failed:
        return None
    return Finding(
        rule_id="DATE_FORMAT_INVALID",
        title="Date metadata in an unexpected format",
        severity=Severity.MEDIUM,
        confidence=0.6,
        explanation=(
            f"The {' and '.join(failed)} date(s) could not be parsed in the "
            "standard PDF date format. This typically results from a non-standard "
            "tool writing the metadata and may warrant a closer look at how the "
            "document was produced."
        ),
        simple_explanation=(
            "The document's dates are not in a standard format. The tool that "
            "produced the file wrote them in an unusual way."
        ),
        category=CATEGORY,
    )


def date_both_missing(meta: ExtractedMetadata) -> Optional[Finding]:
    if (
        not meta.created_date and not meta.created_date_raw
        and not meta.modified_date and not meta.modified_date_raw
    ):
        return Finding(
            rule_id="DATE_BOTH_MISSING",
            title="No creation or modification date recorded",
            severity=Severity.LOW,
            confidence=0.5,
            explanation=(
                "Neither a creation nor a modification date is present in the "
                "document metadata. This is common for scanned documents and "
                "files exported by tools that strip metadata; on its own it is a "
                "weak signal."
            ),
            simple_explanation=(
                "The document has no creation or edit dates. This is common for "
                "scans and files exported by tools that strip metadata."
            ),
            category=CATEGORY,
        )
    return None


RULES: list[Callable[[ExtractedMetadata], Optional[Finding]]] = [
    date_modified_without_created,
    date_modified_before_created,
    date_modified_much_later,
    date_format_invalid,
    date_both_missing,
]
