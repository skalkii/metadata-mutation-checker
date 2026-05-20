"""Smoke tests for the PDF-report renderer and the /analyze.pdf endpoint."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models import (
    ExtractedMetadata,
    Finding,
    MetadataReport,
    RiskLevel,
    Severity,
)
from app.pdf_report import render_report_pdf


def _make_report(findings: list[Finding] | None = None) -> MetadataReport:
    meta = ExtractedMetadata(
        file_name="example.pdf",
        file_size_bytes=2048,
        author="Jane Doe",
        creator="Microsoft Word",
        producer="Microsoft Word",
    )
    return MetadataReport(
        document_name="example.pdf",
        file_type="application/pdf",
        metadata_risk_score=22,
        metadata_risk_level=RiskLevel.LOW,
        summary="Test summary.",
        extracted_metadata=meta,
        findings=findings or [],
        recommended_action="Test action.",
    )


def test_render_report_pdf_returns_pdf_bytes():
    pdf = render_report_pdf(_make_report())
    assert isinstance(pdf, bytes)
    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 800


def test_render_report_pdf_with_findings_simple_mode():
    findings = [
        Finding(
            rule_id="X_TEST",
            title="Test finding",
            severity=Severity.MEDIUM,
            confidence=0.7,
            explanation="Technical wording with jargon.",
            simple_explanation="Plain language version.",
            category="date",
        ),
    ]
    technical = render_report_pdf(_make_report(findings), simple=False)
    simple = render_report_pdf(_make_report(findings), simple=True)
    assert technical.startswith(b"%PDF-")
    assert simple.startswith(b"%PDF-")
    # The two PDFs should not be byte-identical: different explanation text.
    assert technical != simple


@pytest.mark.asyncio
async def test_analyze_pdf_endpoint_returns_pdf(make_pdf):
    pdf_bytes = make_pdf(info={"/Author": "Jane Doe", "/Creator": "Microsoft Word"})
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze.pdf",
            files={"file": ("ok.pdf", pdf_bytes, "application/pdf")},
        )
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.headers["content-disposition"].startswith("attachment;")
    assert resp.content.startswith(b"%PDF-")


@pytest.mark.asyncio
async def test_analyze_pdf_endpoint_supports_simple_mode(make_pdf):
    pdf_bytes = make_pdf()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze.pdf?mode=simple",
            files={"file": ("ok.pdf", pdf_bytes, "application/pdf")},
        )
    assert resp.status_code == 200
    assert resp.content.startswith(b"%PDF-")


@pytest.mark.asyncio
async def test_analyze_pdf_endpoint_rejects_non_pdf():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze.pdf",
            files={"file": ("x.png", b"\x89PNG\r\n\x1a\n", "image/png")},
        )
    assert resp.status_code == 415
