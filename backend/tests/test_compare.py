from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.compare import diff_reports
from app.main import app
from app.models import (
    ExtractedMetadata,
    Finding,
    MetadataReport,
    RiskLevel,
    Severity,
)


def _f(rule_id: str, severity: Severity = Severity.LOW) -> Finding:
    return Finding(
        rule_id=rule_id, title=rule_id, severity=severity,
        confidence=0.5, explanation="x", simple_explanation="x",
        category="date",
    )


def _report(name: str, author: str | None, score: int, findings: list[Finding]) -> MetadataReport:
    meta = ExtractedMetadata(
        file_name=name, file_size_bytes=100, author=author,
    )
    return MetadataReport(
        document_name=name, file_type="application/pdf",
        metadata_risk_score=score, metadata_risk_level=RiskLevel.LOW,
        summary="s", extracted_metadata=meta, findings=findings,
        recommended_action="a",
    )


def test_diff_reports_surfaces_changed_field():
    a = _report("a.pdf", author="Jane Doe", score=5, findings=[])
    b = _report("b.pdf", author="John Smith", score=5, findings=[])
    cmp = diff_reports(a, b)
    fields = {d.field: (d.a, d.b) for d in cmp.metadata_diff}
    assert fields["author"] == ("Jane Doe", "John Smith")
    assert "file_name" in fields  # different filenames also reported


def test_diff_reports_partitions_findings_by_rule_id():
    a = _report("a.pdf", author="x", score=15, findings=[_f("R_COMMON"), _f("R_ONLY_A")])
    b = _report("b.pdf", author="x", score=30, findings=[_f("R_COMMON"), _f("R_ONLY_B")])
    cmp = diff_reports(a, b)
    assert [f.rule_id for f in cmp.findings_diff.only_in_a] == ["R_ONLY_A"]
    assert [f.rule_id for f in cmp.findings_diff.only_in_b] == ["R_ONLY_B"]
    assert [f.rule_id for f in cmp.findings_diff.common] == ["R_COMMON"]
    assert cmp.score_delta == 15


def test_diff_reports_identical_yields_empty_diff():
    a = _report("a.pdf", author="x", score=10, findings=[_f("R")])
    b = _report("a.pdf", author="x", score=10, findings=[_f("R")])
    cmp = diff_reports(a, b)
    assert cmp.metadata_diff == []
    assert cmp.findings_diff.only_in_a == []
    assert cmp.findings_diff.only_in_b == []
    assert [f.rule_id for f in cmp.findings_diff.common] == ["R"]
    assert cmp.score_delta == 0


@pytest.mark.asyncio
async def test_compare_endpoint_returns_diff(make_pdf):
    pdf_a = make_pdf(info={"/Author": "Jane Doe", "/Creator": "Microsoft Word",
                           "/Producer": "Microsoft Word"})
    pdf_b = make_pdf(info={"/Author": "John Smith", "/Creator": "Microsoft Word",
                           "/Producer": "Microsoft Word"})
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/compare",
            files={
                "file_a": ("a.pdf", pdf_a, "application/pdf"),
                "file_b": ("b.pdf", pdf_b, "application/pdf"),
            },
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "metadata_diff" in body
    fields = {d["field"] for d in body["metadata_diff"]}
    assert "author" in fields
    assert "findings_diff" in body
    assert body["a"]["document_name"] == "a.pdf"
    assert body["b"]["document_name"] == "b.pdf"


@pytest.mark.asyncio
async def test_compare_endpoint_rejects_non_pdf(make_pdf):
    pdf_a = make_pdf()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/compare",
            files={
                "file_a": ("a.pdf", pdf_a, "application/pdf"),
                "file_b": ("b.png", b"\x89PNG\r\n", "image/png"),
            },
        )
    assert resp.status_code == 415
