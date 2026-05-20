"""Rules about absent metadata.

These are weak by design. The scoring layer must ensure that a stack of only
missing-metadata signals cannot reach Medium risk on its own (see scoring.py
and its tests)."""

from __future__ import annotations

from typing import Callable, Optional

from app.models import ExtractedMetadata, Finding, Severity

CATEGORY = "missing"


def missing_author(meta: ExtractedMetadata) -> Optional[Finding]:
    if meta.author:
        return None
    return Finding(
        rule_id="MISSING_AUTHOR",
        title="Author field is empty",
        severity=Severity.LOW,
        confidence=0.3,
        explanation=(
            "The document does not record an author. Many legitimate documents "
            "(scans, system-generated reports, files exported by tools that strip "
            "authorship) have this field empty, so this is a weak signal."
        ),
        simple_explanation=(
            "No author name is recorded. This is common — many documents leave "
            "this field empty."
        ),
        category=CATEGORY,
    )


def missing_creator_and_producer(meta: ExtractedMetadata) -> Optional[Finding]:
    if meta.creator or meta.producer:
        return None
    return Finding(
        rule_id="MISSING_CREATOR_AND_PRODUCER",
        title="Both Creator and Producer fields are empty",
        severity=Severity.MEDIUM,
        confidence=0.6,
        explanation=(
            "Neither a creator (authoring application) nor a producer (PDF writer) "
            "is recorded. Most authoring tools set at least one of these; the absence "
            "of both may indicate metadata stripping or generation by an unusual tool, "
            "and is worth reviewing alongside other signals."
        ),
        simple_explanation=(
            "No program name is recorded as the source of this document. Most "
            "documents identify at least one — the absence of both is worth a look."
        ),
        category=CATEGORY,
    )


def missing_all_metadata(meta: ExtractedMetadata) -> Optional[Finding]:
    populated = [
        meta.author, meta.creator, meta.producer, meta.title,
        meta.subject, meta.keywords,
        meta.created_date_raw, meta.modified_date_raw,
    ]
    if any(populated):
        return None
    return Finding(
        rule_id="MISSING_ALL_METADATA",
        title="Document carries no descriptive metadata at all",
        severity=Severity.MEDIUM,
        confidence=0.7,
        explanation=(
            "The document's Info dictionary contains no descriptive metadata: no "
            "author, title, creator, producer, or dates. This pattern is common in "
            "scanned PDFs and in files produced by tools that intentionally strip "
            "metadata, and is informational unless other signals are also present."
        ),
        simple_explanation=(
            "The document has no descriptive details at all — no author, title, "
            "dates, or program information. This is common for scans and stripped "
            "files."
        ),
        category=CATEGORY,
    )


RULES: list[Callable[[ExtractedMetadata], Optional[Finding]]] = [
    missing_author,
    missing_creator_and_producer,
    missing_all_metadata,
]
