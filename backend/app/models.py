"""Pydantic models shared between extractor, rules, scoring, reporting, and API.

This module defines the contract every other layer depends on. Keep it small
and stable — every additional optional field becomes a forever-supported
surface in the JSON report the user downloads.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Callable, Literal

from pydantic import BaseModel, Field

# Closed set of rule categories. Adding a new category requires editing this
# literal — which is exactly the kind of explicit change we want for an
# enum-like field that drives report grouping in the UI.
Category = Literal["date", "tool", "structural", "missing"]


class Severity(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class RiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class Finding(BaseModel):
    """A single observed signal. Never a verdict.

    `rule_id` is the stable machine-readable identifier (e.g.
    "DATE_MODIFIED_BEFORE_CREATED") used for traceability between the JSON
    report and the source rule function.

    Two explanations are provided so the UI can offer both technical and
    plain-language modes. The technical form is for engineers/auditors; the
    simple form is for loan officers and non-technical reviewers.
    """

    rule_id: str
    title: str
    severity: Severity
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str            # technical-mode text
    simple_explanation: str     # plain-language text
    category: Category


class ExtractedMetadata(BaseModel):
    """Raw metadata pulled from a PDF — most fields are nullable because
    real PDFs constantly omit them. Missing values are not errors."""

    file_name: str
    file_size_bytes: int
    file_type: str = "application/pdf"
    pdf_version: str | None = None
    created_date: str | None = None  # ISO 8601 if parseable
    modified_date: str | None = None
    created_date_raw: str | None = None  # original D: string, for transparency
    modified_date_raw: str | None = None
    author: str | None = None
    creator: str | None = None
    producer: str | None = None
    title: str | None = None
    subject: str | None = None
    keywords: str | None = None
    page_count: int | None = None
    encrypted: bool | None = None
    has_xmp: bool = False
    has_incremental_updates: bool | None = None
    xmp_metadata: dict[str, Any] | None = None


class MetadataReport(BaseModel):
    """The full report returned to the frontend and serialized as the
    downloadable JSON file."""

    document_name: str
    file_type: str
    metadata_risk_score: int = Field(ge=0, le=100)
    metadata_risk_level: RiskLevel
    summary: str
    extracted_metadata: ExtractedMetadata
    findings: list[Finding]
    recommended_action: str


# Public alias for rule callables. Defined here (rather than in engine.py) so
# rule modules can import it without a circular dependency on the engine.
RuleFn = Callable[[ExtractedMetadata], "Finding | None"]
