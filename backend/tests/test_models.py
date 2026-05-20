"""Models are the cross-layer contract. Catch breakage here, not at runtime."""

import pytest
from pydantic import ValidationError

from app.models import (
    ExtractedMetadata,
    Finding,
    MetadataReport,
    RiskLevel,
    Severity,
)


def test_finding_roundtrip():
    f = Finding(
        rule_id="X_TEST",
        title="A test finding",
        severity=Severity.LOW,
        confidence=0.5,
        explanation="something was observed and may indicate a thing",
        simple_explanation="something showed up, may mean something",
        category="date",
    )
    assert Finding.model_validate(f.model_dump()) == f


def test_finding_rejects_confidence_out_of_range():
    with pytest.raises(ValidationError):
        Finding(
            rule_id="X",
            title="t",
            severity=Severity.LOW,
            confidence=1.5,
            explanation="e",
            simple_explanation="e",
            category="date",
        )
    with pytest.raises(ValidationError):
        Finding(
            rule_id="X",
            title="t",
            severity=Severity.LOW,
            confidence=-0.1,
            explanation="e",
            simple_explanation="e",
            category="date",
        )


def test_extracted_metadata_minimum_fields():
    meta = ExtractedMetadata(file_name="x.pdf", file_size_bytes=1024)
    assert meta.author is None
    assert meta.has_xmp is False
    assert meta.file_type == "application/pdf"


def test_extracted_metadata_roundtrip_with_xmp():
    meta = ExtractedMetadata(
        file_name="x.pdf",
        file_size_bytes=2048,
        author="Jane",
        xmp_metadata={"dc:creator": "Jane"},
        has_xmp=True,
    )
    assert ExtractedMetadata.model_validate(meta.model_dump()) == meta


def test_metadata_report_clamps_score_range():
    base = ExtractedMetadata(file_name="x.pdf", file_size_bytes=1)
    with pytest.raises(ValidationError):
        MetadataReport(
            document_name="x.pdf",
            file_type="application/pdf",
            metadata_risk_score=101,
            metadata_risk_level=RiskLevel.LOW,
            summary="s",
            extracted_metadata=base,
            findings=[],
            recommended_action="a",
        )
    with pytest.raises(ValidationError):
        MetadataReport(
            document_name="x.pdf",
            file_type="application/pdf",
            metadata_risk_score=-1,
            metadata_risk_level=RiskLevel.LOW,
            summary="s",
            extracted_metadata=base,
            findings=[],
            recommended_action="a",
        )


def test_severity_and_risk_level_are_string_enums():
    # JSON-friendly: serializes as strings, not ints.
    f = Finding(
        rule_id="X",
        title="t",
        severity=Severity.HIGH,
        confidence=0.9,
        explanation="e",
        simple_explanation="e",
        category="date",
    )
    assert f.model_dump()["severity"] == "High"
