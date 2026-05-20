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
async def test_analyze_pdf_endpoint_sanitizes_filename_in_disposition(make_pdf):
    """Filename is attacker-controlled. Header-meaningful characters (quote,
    CRLF, semicolon, equals) must not survive into the Content-Disposition
    value beyond the structural separators the server itself emits."""
    pdf_bytes = make_pdf()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze.pdf",
            files={
                "file": (
                    'evil"; injected="\r\nX-Pwn: 1\r\nfoo.pdf',
                    pdf_bytes,
                    "application/pdf",
                ),
            },
        )
    assert resp.status_code == 200
    disp = resp.headers["content-disposition"]
    # Exactly one separator between attachment and filename.
    assert disp.startswith("attachment; filename=")
    assert disp.count(";") == 1
    # Exactly two double-quotes (the wrapping pair) — no inner escapes.
    assert disp.count('"') == 2
    # No CRLF or equals injected by the user's filename.
    assert "\r" not in disp and "\n" not in disp
    # The sanitized base ends with .report.pdf
    assert disp.rstrip('"').endswith(".report.pdf")


def test_para_helper_escapes_html_markup():
    """`_para` is the only Paragraph entry-point for user-controlled strings.
    It must HTML-escape so reportlab does not interpret <b>, <a href=...>, etc."""
    from app.pdf_report import _para, _styles

    styles = _styles()
    p = _para('<a href="javascript:alert(1)">click</a>', styles["body"])
    # reportlab stores the parsed source on the Paragraph; verify the markup
    # was escaped before reportlab saw it (no live <a> tag).
    rendered = getattr(p, "text", None) or str(p.__dict__.get("text", ""))
    assert "<a href" not in rendered
    assert "&lt;a href" in rendered


def test_render_pdf_with_crafted_metadata_does_not_raise():
    """Smoke: a finding carrying HTML/XML markup in its strings must render
    without raising and produce a valid PDF."""
    findings = [
        Finding(
            rule_id="TEST",
            title="<script>alert(1)</script>",
            severity=Severity.LOW,
            confidence=0.4,
            explanation='Author <a href="javascript:alert(1)">click</a>',
            simple_explanation="<b>plain</b>",
            category="tool",
        ),
    ]
    pdf_bytes = render_report_pdf(_make_report(findings))
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1000


@pytest.mark.asyncio
async def test_analyze_pdf_endpoint_rejects_non_pdf():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze.pdf",
            files={"file": ("x.png", b"\x89PNG\r\n\x1a\n", "image/png")},
        )
    assert resp.status_code == 415
