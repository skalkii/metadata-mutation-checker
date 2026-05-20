"""Integration tests for the HTTP boundary. Uses httpx ASGITransport to
hit the FastAPI app in-process — no live server needed."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health_returns_ok():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_analyze_happy_path(make_pdf):
    pdf_bytes = make_pdf(info={"/Author": "Jane Doe", "/Creator": "Microsoft Word"})
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze",
            files={"file": ("ok.pdf", pdf_bytes, "application/pdf")},
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["document_name"] == "ok.pdf"
    assert body["file_type"] == "application/pdf"
    assert body["metadata_risk_level"] in ("Low", "Medium", "High")
    assert isinstance(body["findings"], list)
    assert "summary" in body and body["summary"]
    assert "recommended_action" in body and body["recommended_action"]
    assert body["extracted_metadata"]["author"] == "Jane Doe"


@pytest.mark.asyncio
async def test_analyze_rejects_non_pdf_content_type():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze",
            files={"file": ("image.png", b"\x89PNG\r\n\x1a\n...", "image/png")},
        )
    assert resp.status_code == 415
    assert "PDF" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_analyze_rejects_invalid_magic_bytes():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze",
            files={"file": ("fake.pdf", b"not a pdf at all", "application/pdf")},
        )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_analyze_rejects_oversize_file():
    huge = b"%PDF-1.4\n" + (b"a" * (21 * 1024 * 1024))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze",
            files={"file": ("huge.pdf", huge, "application/pdf")},
        )
    assert resp.status_code == 413


@pytest.mark.asyncio
async def test_analyze_modified_before_created_finding_present(make_pdf):
    pdf_bytes = make_pdf(info={
        "/CreationDate": "D:20240315000000",
        "/ModDate": "D:20240101000000",
    })
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/analyze",
            files={"file": ("weird.pdf", pdf_bytes, "application/pdf")},
        )
    assert resp.status_code == 200
    body = resp.json()
    rule_ids = {f["rule_id"] for f in body["findings"]}
    assert "DATE_MODIFIED_BEFORE_CREATED" in rule_ids
    # Even with this strong signal, must not auto-escalate to High alone.
    assert body["metadata_risk_level"] in ("Low", "Medium")
