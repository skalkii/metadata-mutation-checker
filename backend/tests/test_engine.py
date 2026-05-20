from __future__ import annotations

from app.models import ExtractedMetadata, Finding, Severity
from app.rules import engine


def _meta(**kwargs) -> ExtractedMetadata:
    base = dict(file_name="x.pdf", file_size_bytes=100)
    base.update(kwargs)
    return ExtractedMetadata(**base)


def test_engine_returns_all_findings_on_empty_pdf_metadata():
    # An empty metadata object triggers several signals: missing author,
    # missing creator+producer, missing all, both dates missing.
    findings = engine.run_rules(_meta())
    rule_ids = {f.rule_id for f in findings}
    assert {"MISSING_AUTHOR", "MISSING_CREATOR_AND_PRODUCER",
            "MISSING_ALL_METADATA", "DATE_BOTH_MISSING"}.issubset(rule_ids)


def test_engine_returns_no_findings_for_clean_metadata():
    m = _meta(
        author="Jane Doe",
        creator="Microsoft Word",
        producer="Microsoft Word",
        title="Mortgage application",
        created_date="2024-01-01T00:00:00",
        created_date_raw="D:20240101000000",
        modified_date="2024-01-02T00:00:00",
        modified_date_raw="D:20240102000000",
    )
    findings = engine.run_rules(m)
    assert findings == []


def test_engine_isolates_buggy_rule():
    def good_rule(meta: ExtractedMetadata):
        return Finding(
            rule_id="GOOD",
            title="ok",
            severity=Severity.LOW,
            confidence=0.5,
            explanation="weak signal",
            simple_explanation="weak signal in plain words",
            category="date",
        )

    def buggy_rule(meta: ExtractedMetadata):
        raise RuntimeError("boom")

    findings = engine.run_rules(_meta(), rules=[buggy_rule, good_rule])
    assert len(findings) == 1
    assert findings[0].rule_id == "GOOD"


def test_engine_rule_order_is_stable():
    def rule_a(meta):
        return Finding(rule_id="A", title="a", severity=Severity.LOW,
                       confidence=0.5, explanation="x", simple_explanation="x",
                       category="date")

    def rule_b(meta):
        return Finding(rule_id="B", title="b", severity=Severity.LOW,
                       confidence=0.5, explanation="x", simple_explanation="x",
                       category="date")

    findings = engine.run_rules(_meta(), rules=[rule_a, rule_b])
    assert [f.rule_id for f in findings] == ["A", "B"]
