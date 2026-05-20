"""Diff two MetadataReports produced from different PDFs.

Pure function: takes two reports, returns a structured comparison. No I/O,
no rule logic — just set arithmetic on the already-extracted facts."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from app.models import Finding, MetadataReport

# Fields surfaced to the user in the diff. Skip free-form / large fields
# (xmp_metadata is opaque; file_size_bytes is shown elsewhere).
_DIFF_FIELDS: tuple[str, ...] = (
    "file_name",
    "file_size_bytes",
    "pdf_version",
    "created_date",
    "modified_date",
    "created_date_raw",
    "modified_date_raw",
    "author",
    "creator",
    "producer",
    "title",
    "subject",
    "keywords",
    "page_count",
    "encrypted",
    "has_xmp",
    "has_incremental_updates",
)


class FieldDiff(BaseModel):
    field: str
    a: Any | None
    b: Any | None


class FindingsDiff(BaseModel):
    only_in_a: list[Finding]
    only_in_b: list[Finding]
    common: list[Finding]  # the version from A (B's is identical by rule_id)


class CompareReport(BaseModel):
    a: MetadataReport
    b: MetadataReport
    metadata_diff: list[FieldDiff]
    findings_diff: FindingsDiff
    score_delta: int  # b.score - a.score


def diff_reports(a: MetadataReport, b: MetadataReport) -> CompareReport:
    meta_a = a.extracted_metadata.model_dump()
    meta_b = b.extracted_metadata.model_dump()

    field_diffs: list[FieldDiff] = []
    for field in _DIFF_FIELDS:
        va = meta_a.get(field)
        vb = meta_b.get(field)
        if va != vb:
            field_diffs.append(FieldDiff(field=field, a=va, b=vb))

    by_id_a = {f.rule_id: f for f in a.findings}
    by_id_b = {f.rule_id: f for f in b.findings}
    only_a_ids = sorted(set(by_id_a) - set(by_id_b))
    only_b_ids = sorted(set(by_id_b) - set(by_id_a))
    common_ids = sorted(set(by_id_a) & set(by_id_b))

    findings_diff = FindingsDiff(
        only_in_a=[by_id_a[i] for i in only_a_ids],
        only_in_b=[by_id_b[i] for i in only_b_ids],
        common=[by_id_a[i] for i in common_ids],
    )

    return CompareReport(
        a=a,
        b=b,
        metadata_diff=field_diffs,
        findings_diff=findings_diff,
        score_delta=b.metadata_risk_score - a.metadata_risk_score,
    )
