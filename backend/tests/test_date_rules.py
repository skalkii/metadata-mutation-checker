"""Each date rule: one triggering input, one non-triggering input."""

from __future__ import annotations

import pytest

from app.extractor import extract_pdf_metadata
from app.models import ExtractedMetadata, Severity
from app.rules import date_rules


def _meta(**kwargs) -> ExtractedMetadata:
    base = dict(file_name="x.pdf", file_size_bytes=100)
    base.update(kwargs)
    return ExtractedMetadata(**base)


# ---------- DATE_MODIFIED_NO_CREATED ----------

def test_modified_without_created_triggers():
    m = _meta(modified_date="2024-03-15T12:00:00", modified_date_raw="D:20240315120000")
    f = date_rules.date_modified_without_created(m)
    assert f is not None
    assert f.rule_id == "DATE_MODIFIED_NO_CREATED"
    assert f.severity == Severity.MEDIUM


def test_modified_without_created_does_not_trigger_when_both_present():
    m = _meta(
        created_date="2024-01-01T00:00:00", created_date_raw="D:20240101000000",
        modified_date="2024-03-15T12:00:00", modified_date_raw="D:20240315120000",
    )
    assert date_rules.date_modified_without_created(m) is None


# ---------- DATE_MODIFIED_BEFORE_CREATED ----------

def test_modified_before_created_triggers():
    m = _meta(
        created_date="2024-03-15T00:00:00", created_date_raw="D:20240315000000",
        modified_date="2024-01-01T00:00:00", modified_date_raw="D:20240101000000",
    )
    f = date_rules.date_modified_before_created(m)
    assert f is not None
    assert f.rule_id == "DATE_MODIFIED_BEFORE_CREATED"
    assert f.severity == Severity.HIGH
    # Hedging present:
    assert any(word in f.explanation.lower() for word in ("may", "can"))


def test_modified_before_created_does_not_trigger_normal_order():
    m = _meta(
        created_date="2024-01-01T00:00:00", created_date_raw="D:20240101000000",
        modified_date="2024-03-15T00:00:00", modified_date_raw="D:20240315000000",
    )
    assert date_rules.date_modified_before_created(m) is None


# ---------- DATE_MODIFIED_MUCH_LATER ----------

def test_modified_much_later_triggers():
    m = _meta(
        created_date="2020-01-01T00:00:00", created_date_raw="D:20200101000000",
        modified_date="2024-01-01T00:00:00", modified_date_raw="D:20240101000000",
    )
    f = date_rules.date_modified_much_later(m)
    assert f is not None
    assert f.severity == Severity.LOW


def test_modified_much_later_does_not_trigger_within_year():
    m = _meta(
        created_date="2024-01-01T00:00:00", created_date_raw="D:20240101000000",
        modified_date="2024-03-15T00:00:00", modified_date_raw="D:20240315000000",
    )
    assert date_rules.date_modified_much_later(m) is None


# ---------- DATE_FORMAT_INVALID ----------

def test_date_format_invalid_triggers():
    m = _meta(modified_date_raw="not a date", modified_date=None)
    f = date_rules.date_format_invalid(m)
    assert f is not None
    assert f.severity == Severity.MEDIUM


def test_date_format_invalid_does_not_trigger_when_parseable():
    m = _meta(
        modified_date="2024-03-15T00:00:00",
        modified_date_raw="D:20240315000000",
    )
    assert date_rules.date_format_invalid(m) is None


# ---------- DATE_BOTH_MISSING ----------

def test_both_missing_triggers():
    m = _meta()
    f = date_rules.date_both_missing(m)
    assert f is not None
    assert f.severity == Severity.LOW


def test_both_missing_does_not_trigger_when_either_present():
    m = _meta(modified_date_raw="D:20240101000000")
    assert date_rules.date_both_missing(m) is None


# ---------- Explanations are hedged (spec §4) ----------

@pytest.mark.parametrize("rule_fn,trigger_meta", [
    (date_rules.date_modified_without_created,
     _meta(modified_date="2024-03-15T12:00:00", modified_date_raw="D:20240315120000")),
    (date_rules.date_modified_before_created,
     _meta(
        created_date="2024-03-15T00:00:00", created_date_raw="D:20240315000000",
        modified_date="2024-01-01T00:00:00", modified_date_raw="D:20240101000000",
     )),
    (date_rules.date_modified_much_later,
     _meta(
        created_date="2020-01-01T00:00:00", created_date_raw="D:20200101000000",
        modified_date="2024-01-01T00:00:00", modified_date_raw="D:20240101000000",
     )),
    (date_rules.date_format_invalid,
     _meta(modified_date_raw="garbage")),
    (date_rules.date_both_missing, _meta()),
])
def test_date_rule_explanations_are_hedged_and_not_accusatory(rule_fn, trigger_meta):
    f = rule_fn(trigger_meta)
    assert f is not None
    text = f.explanation.lower()
    assert any(w in text for w in ("may", "can", "typically", "common", "weak", "warrants"))
    for banned in ("fraud", "forgery", "tampered", "evidence of"):
        assert banned not in text


def test_rules_export_list_includes_every_rule():
    # Test membership, not the count, so adding a new rule with a missing
    # registration fails the test instead of just changing a magic number.
    assert {
        date_rules.date_modified_without_created,
        date_rules.date_modified_before_created,
        date_rules.date_modified_much_later,
        date_rules.date_format_invalid,
        date_rules.date_both_missing,
    } == set(date_rules.RULES)


def test_every_date_rule_provides_simple_explanation():
    """Every triggered finding must include a non-empty plain-language form."""
    triggers = [
        _meta(modified_date="2024-03-15T12:00:00",
              modified_date_raw="D:20240315120000"),
        _meta(
            created_date="2024-03-15T00:00:00", created_date_raw="D:20240315000000",
            modified_date="2024-01-01T00:00:00", modified_date_raw="D:20240101000000",
        ),
        _meta(
            created_date="2020-01-01T00:00:00", created_date_raw="D:20200101000000",
            modified_date="2024-01-01T00:00:00", modified_date_raw="D:20240101000000",
        ),
        _meta(modified_date_raw="garbage"),
        _meta(),
    ]
    for rule, m in zip(date_rules.RULES, triggers):
        f = rule(m)
        assert f is not None, rule.__name__
        assert f.simple_explanation, rule.__name__
        # Simple text should not contain spec/jargon vocabulary.
        for jargon in ("info dictionary", "XMP", "%%EOF"):
            assert jargon.lower() not in f.simple_explanation.lower()


# ---------- Integration with a real make_pdf fixture ----------

def test_modified_before_created_triggers_on_real_pdf(make_pdf):
    pdf_bytes = make_pdf(info={
        "/CreationDate": "D:20240315000000",
        "/ModDate": "D:20240101000000",
    })
    meta = extract_pdf_metadata(pdf_bytes, "x.pdf")
    f = date_rules.date_modified_before_created(meta)
    assert f is not None
