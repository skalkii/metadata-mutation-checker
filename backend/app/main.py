"""HTTP boundary. Validates input, orchestrates the analysis pipeline,
returns a MetadataReport. No business logic lives here."""

from __future__ import annotations

import os

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.extractor import extract_pdf_metadata
from app.models import MetadataReport
from app.reporting import build_recommended_action, build_summary
from app.rules.engine import run_rules
from app.scoring import compute_risk_score, risk_level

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


@app.post("/analyze", response_model=MetadataReport)
async def analyze(file: UploadFile = File(...)) -> MetadataReport:
    data = await file.read()

    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 20 MB).")

    filename = (file.filename or "").strip()
    content_type = (file.content_type or "").lower()
    looks_like_pdf = (
        content_type == "application/pdf"
        or filename.lower().endswith(".pdf")
    )
    if not looks_like_pdf:
        raise HTTPException(
            status_code=415,
            detail="Only PDF files are supported.",
        )

    if not data.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="File does not appear to be a valid PDF.",
        )

    try:
        metadata = extract_pdf_metadata(data, filename or "upload.pdf")
    except Exception as exc:  # noqa: BLE001 — preserve the source error message
        raise HTTPException(
            status_code=400,
            detail=f"Could not parse PDF: {exc.__class__.__name__}",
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
