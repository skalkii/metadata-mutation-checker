from __future__ import annotations

from app.models import ExtractedMetadata, Severity
from app.rules import missing_rules


def _meta(**kwargs) -> ExtractedMetadata:
    base = dict(file_name="x.pdf", file_size_bytes=100)
    base.update(kwargs)
    return ExtractedMetadata(**base)


def test_missing_author_triggers_low():
    m = _meta()
    f = missing_rules.missing_author(m)
    assert f is not None
    assert f.severity == Severity.LOW


def test_missing_author_does_not_trigger_when_present():
    m = _meta(author="Jane Doe")
    assert missing_rules.missing_author(m) is None


def test_missing_creator_and_producer_triggers_medium():
    m = _meta()
    f = missing_rules.missing_creator_and_producer(m)
    assert f is not None
    assert f.severity == Severity.MEDIUM


def test_missing_creator_and_producer_skips_when_creator_present():
    m = _meta(creator="Microsoft Word")
    assert missing_rules.missing_creator_and_producer(m) is None


def test_missing_creator_and_producer_skips_when_producer_present():
    m = _meta(producer="Adobe Acrobat")
    assert missing_rules.missing_creator_and_producer(m) is None


def test_missing_all_metadata_triggers_when_truly_empty():
    m = _meta()
    f = missing_rules.missing_all_metadata(m)
    assert f is not None


def test_missing_all_metadata_skips_when_any_field_present():
    m = _meta(title="Something")
    assert missing_rules.missing_all_metadata(m) is None


def test_rules_export_list_includes_every_rule():
    assert {
        missing_rules.missing_author,
        missing_rules.missing_creator_and_producer,
        missing_rules.missing_all_metadata,
    } == set(missing_rules.RULES)
