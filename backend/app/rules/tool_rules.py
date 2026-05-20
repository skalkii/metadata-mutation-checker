"""Rules about the authoring/processing tools that touched the document.

Reminder from the spec: a PDF that passed through Preview or Acrobat is NOT
suspicious by itself — those tools are part of normal workflows. Explanations
must reflect that. These rules contribute Low-severity signals; combinations
with other findings are what matter for the final score.
"""

from __future__ import annotations

from typing import Callable, Optional

from app.models import ExtractedMetadata, Finding, Severity

CATEGORY = "tool"

# Editors that commonly appear in /Creator or /Producer for files that have
# been re-saved or post-processed. Keys are case-insensitive substrings;
# values are human-readable names used in explanations.
SUSPICIOUS_EDITORS: dict[str, str] = {
    "preview": "Apple Preview",
    "acrobat": "Adobe Acrobat",
    "photoshop": "Adobe Photoshop",
    "illustrator": "Adobe Illustrator",
    "canva": "Canva",
    "ilovepdf": "iLovePDF (online editor)",
    "smallpdf": "Smallpdf (online editor)",
    "pdfescape": "PDFescape (online editor)",
    "sejda": "Sejda (online editor)",
    "scanner": "scanner software",
    "scansnap": "scanner software",
    "wkhtmltopdf": "wkhtmltopdf",
}


def _match_editor(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    lowered = value.lower()
    for needle, display in SUSPICIOUS_EDITORS.items():
        if needle in lowered:
            return display
    return None


def tool_creator_producer_mismatch(meta: ExtractedMetadata) -> Optional[Finding]:
    if not (meta.creator and meta.producer):
        return None
    # We compare only the first word/family. "Microsoft Word" and "Microsoft
    # Word 2019" should not count as a mismatch.
    creator_token = meta.creator.strip().lower().split()[0]
    producer_token = meta.producer.strip().lower().split()[0]
    if creator_token == producer_token:
        return None
    return Finding(
        rule_id="TOOL_CREATOR_PRODUCER_MISMATCH",
        title="Different tools recorded as Creator and Producer",
        severity=Severity.LOW,
        confidence=0.5,
        explanation=(
            f"The document records '{meta.creator}' as the Creator and "
            f"'{meta.producer}' as the Producer. Documents are routinely "
            "processed through multiple tools during normal workflows "
            "(for example, authored in Word and exported to PDF via Acrobat), "
            "so this is a contextual signal rather than evidence of modification."
        ),
        category=CATEGORY,
    )


def tool_editor_in_producer(meta: ExtractedMetadata) -> Optional[Finding]:
    display = _match_editor(meta.producer)
    if not display:
        return None
    return Finding(
        rule_id="TOOL_EDITOR_IN_PRODUCER",
        title=f"Producer is associated with an editing or conversion tool ({display})",
        severity=Severity.LOW,
        confidence=0.5,
        explanation=(
            f"The Producer metadata identifies {display}, which is commonly used to "
            "view, re-save, or convert PDFs. This is normal in many workflows and is "
            "not by itself indicative of modification; the signal becomes more "
            "meaningful when other indicators are also present."
        ),
        category=CATEGORY,
    )


def tool_editor_in_creator(meta: ExtractedMetadata) -> Optional[Finding]:
    display = _match_editor(meta.creator)
    if not display:
        return None
    return Finding(
        rule_id="TOOL_EDITOR_IN_CREATOR",
        title=f"Creator is associated with an editing or conversion tool ({display})",
        severity=Severity.LOW,
        confidence=0.4,
        explanation=(
            f"The Creator metadata identifies {display}. Many documents are legitimately "
            "edited or re-exported through such tools; treat this as a weak signal that "
            "should be combined with other indicators before drawing any conclusion."
        ),
        category=CATEGORY,
    )


RULES: list[Callable[[ExtractedMetadata], Optional[Finding]]] = [
    tool_creator_producer_mismatch,
    tool_editor_in_producer,
    tool_editor_in_creator,
]
