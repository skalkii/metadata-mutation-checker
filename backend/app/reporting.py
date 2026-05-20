"""Human-readable summary and recommended-action text.

All wording is deliberately reserved. The spec calls out (§4) that a
metadata checker that "screams fraud because someone opened a PDF in
Preview" is a drama machine, not a forensic tool. We frame findings as
signals to review, never as proven tampering."""

from __future__ import annotations

from app.models import Finding, RiskLevel


def build_summary(level: RiskLevel, findings: list[Finding]) -> str:
    if not findings:
        return (
            "No notable metadata indicators were detected. Standard metadata "
            "patterns are present and the document appears consistent with a "
            "typical PDF workflow."
        )
    if level == RiskLevel.LOW:
        return (
            "The document shows minor metadata signals that are common in "
            "normally processed files. None of the indicators strongly "
            "suggest post-creation modification."
        )
    if level == RiskLevel.MEDIUM:
        return (
            "The document contains metadata patterns that may indicate "
            "post-creation modification. These signals should be reviewed, "
            "but they do not by themselves confirm tampering."
        )
    return (
        "The document contains multiple metadata indicators that warrant "
        "closer review. These signals do not prove the document has been "
        "altered, but the combination is unusual enough to justify manual "
        "inspection before relying on it for high-value decisions."
    )


def build_recommended_action(level: RiskLevel) -> str:
    if level == RiskLevel.LOW:
        return "No action required beyond standard handling."
    if level == RiskLevel.MEDIUM:
        return (
            "Review the document manually if it is part of a high-value or "
            "sensitive process. Where possible, corroborate key information "
            "against other sources."
        )
    return (
        "Manually inspect the document, request the original source where "
        "possible, and corroborate its contents through independent evidence "
        "before relying on it."
    )
