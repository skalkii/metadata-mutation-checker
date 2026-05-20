"""Pydantic models shared between extractor, rules, scoring, reporting, and API.

This module defines the contract every other layer depends on. Keep it small
and stable — every additional optional field becomes a forever-supported
surface in the JSON report the user downloads.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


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
    category: str  # "date" | "tool" | "structural" | "missing"


class ExtractedMetadata(BaseModel):
    """Raw metadata pulled from a PDF — everything below is Optional because
    real PDFs constantly omit fields. Missing values are not errors."""

    file_name: str
    file_size_bytes: int
    file_type: str = "application/pdf"
    pdf_version: Optional[str] = None
    created_date: Optional[str] = None  # ISO 8601 if parseable
    modified_date: Optional[str] = None
    created_date_raw: Optional[str] = None  # original D: string, for transparency
    modified_date_raw: Optional[str] = None
    author: Optional[str] = None
    creator: Optional[str] = None
    producer: Optional[str] = None
    title: Optional[str] = None
    subject: Optional[str] = None
    keywords: Optional[str] = None
    page_count: Optional[int] = None
    encrypted: Optional[bool] = None
    has_xmp: bool = False
    has_incremental_updates: Optional[bool] = None
    xmp_metadata: Optional[dict[str, Any]] = None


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
