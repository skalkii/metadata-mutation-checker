"""HTTP boundary. Validates input, orchestrates the analysis pipeline,
returns a MetadataReport. No business logic lives here."""

from __future__ import annotations

import logging
import os
import re

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.compare import CompareReport, diff_reports
from app.extractor import extract_pdf_metadata
from app.models import MetadataReport
from app.pdf_report import render_report_pdf
from app.reporting import build_recommended_action, build_summary
from app.rules.engine import run_rules
from app.scoring import compute_risk_score, risk_level

logger = logging.getLogger(__name__)

# Conservative filename sanitizer used in the Content-Disposition header. The
# uploaded filename is attacker-controlled, so strip everything outside a safe
# ASCII subset before interpolating it into an HTTP header value.
_FILENAME_SAFE = re.compile(r"[^A-Za-z0-9._\-]+")


def _safe_filename_base(filename: str | None, fallback: str = "report") -> str:
    name = (filename or "").rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    name = name.rsplit(".", 1)[0] if "." in name else name
    cleaned = _FILENAME_SAFE.sub("_", name).strip("._-")
    return cleaned or fallback

MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB

# Allowed origins for browser uploads. Configure via the
# `ALLOWED_ORIGINS` env var (comma-separated). Defaults cover the local Vite
# dev server. In production, set this to your deployed frontend origin(s),
# e.g. `ALLOWED_ORIGINS=https://your-app.vercel.app`.
_DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("ALLOWED_ORIGINS", _DEFAULT_ORIGINS).split(",")
    if origin.strip()
]
# Optional regex for previews and ephemeral deploys (e.g. Vercel preview URLs).
ALLOWED_ORIGIN_REGEX = os.environ.get("ALLOWED_ORIGIN_REGEX") or None

app = FastAPI(
    title="Document Metadata Mutation Checker",
    version="1.0.0",
    description=(
        "Analyzes uploaded PDFs and surfaces metadata indicators that may "
        "warrant review. Findings are framed as signals, not verdicts."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=ALLOWED_ORIGIN_REGEX,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


def _validate_pdf_upload(data: bytes, filename: str, content_type: str) -> None:
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 20 MB).")
    looks_like_pdf = (
        content_type.lower() == "application/pdf"
        or filename.lower().endswith(".pdf")
    )
    if not looks_like_pdf:
        raise HTTPException(status_code=415, detail="Only PDF files are supported.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="File does not appear to be a valid PDF.",
        )


def _analyze_bytes(data: bytes, filename: str) -> MetadataReport:
    try:
        metadata = extract_pdf_metadata(data, filename or "upload.pdf")
    except Exception as exc:  # noqa: BLE001 — preserve the source error message
        # Log the full traceback so a bug in extraction is debuggable; the
        # response is intentionally generic to avoid leaking internals.
        logger.exception("Unhandled error extracting metadata from %s", filename)
        raise HTTPException(
            status_code=400,
            detail="Could not parse PDF: the file may be malformed or unsupported.",
        ) from exc

    findings = run_rules(metadata)
    score = compute_risk_score(findings)
    level = risk_level(score)

    return MetadataReport(
        document_name=metadata.file_name,
        file_type=metadata.file_type,
        metadata_risk_score=score,
        metadata_risk_level=level,
        summary=build_summary(level, findings),
        extracted_metadata=metadata,
        findings=findings,
        recommended_action=build_recommended_action(level),
    )


@app.post("/analyze", response_model=MetadataReport)
async def analyze(file: UploadFile = File(...)) -> MetadataReport:
    data = await file.read()
    filename = (file.filename or "").strip()
    content_type = file.content_type or ""
    _validate_pdf_upload(data, filename, content_type)
    return _analyze_bytes(data, filename)


@app.post("/compare", response_model=CompareReport)
async def compare(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
) -> CompareReport:
    """Analyze two PDFs and return a structured metadata + findings diff."""
    data_a = await file_a.read()
    data_b = await file_b.read()
    _validate_pdf_upload(data_a, file_a.filename or "", file_a.content_type or "")
    _validate_pdf_upload(data_b, file_b.filename or "", file_b.content_type or "")
    report_a = _analyze_bytes(data_a, (file_a.filename or "a.pdf").strip())
    report_b = _analyze_bytes(data_b, (file_b.filename or "b.pdf").strip())
    return diff_reports(report_a, report_b)


@app.post("/analyze.pdf")
async def analyze_as_pdf(
    file: UploadFile = File(...),
    mode: str = Query("technical", pattern="^(technical|simple)$"),
) -> Response:
    """Same input as `/analyze` but returns a styled PDF report instead of JSON."""
    data = await file.read()
    filename = (file.filename or "").strip()
    content_type = file.content_type or ""
    _validate_pdf_upload(data, filename, content_type)
    report = _analyze_bytes(data, filename)
    pdf_bytes = render_report_pdf(report, simple=(mode == "simple"))
    safe_base = _safe_filename_base(filename, fallback="report")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_base}.report.pdf"',
        },
    )
