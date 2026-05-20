from __future__ import annotations

from app.models import ExtractedMetadata, Severity
from app.rules import structural_rules


def _meta(**kwargs) -> ExtractedMetadata:
    base = dict(file_name="x.pdf", file_size_bytes=100)
    base.update(kwargs)
    return ExtractedMetadata(**base)


def test_incremental_updates_triggers_medium():
    m = _meta(has_incremental_updates=True)
    f = structural_rules.struct_incremental_updates(m)
    assert f is not None
    assert f.severity == Severity.MEDIUM


def test_incremental_updates_does_not_trigger_when_false():
    m = _meta(has_incremental_updates=False)
    assert structural_rules.struct_incremental_updates(m) is None


def test_xmp_info_author_mismatch_triggers():
    m = _meta(
        author="Jane Doe",
        has_xmp=True,
        xmp_metadata={"dc:creator": "John Smith"},
    )
    f = structural_rules.struct_xmp_info_author_mismatch(m)
    assert f is not None
    assert f.severity == Severity.LOW


def test_xmp_info_author_match_does_not_trigger():
    m = _meta(
        author="Jane Doe",
        has_xmp=True,
        xmp_metadata={"dc:creator": "Jane Doe"},
    )
    assert structural_rules.struct_xmp_info_author_mismatch(m) is None


def test_xmp_info_author_xmp_list_form():
    m = _meta(
        author="Jane Doe",
        has_xmp=True,
        xmp_metadata={"dc:creator": ["John Smith"]},
    )
    f = structural_rules.struct_xmp_info_author_mismatch(m)
    assert f is not None


def test_xmp_info_author_pikepdf_uri_expanded_form():
    # pikepdf returns keys as "{namespace-uri}localname".
    m = _meta(
        author="Jane Doe",
        has_xmp=True,
        xmp_metadata={
            "{http://purl.org/dc/elements/1.1/}creator": ["John Smith"]
        },
    )
    f = structural_rules.struct_xmp_info_author_mismatch(m)
    assert f is not None
    assert "John Smith" in f.explanation


def test_encrypted_triggers_low_informational():
    m = _meta(encrypted=True)
    f = structural_rules.struct_encrypted(m)
    assert f is not None
    assert f.severity == Severity.LOW
    assert "informational" in f.explanation.lower()


def test_encrypted_does_not_trigger_when_false():
    m = _meta(encrypted=False)
    assert structural_rules.struct_encrypted(m) is None


def test_rules_export_list_includes_every_rule():
    assert {
        structural_rules.struct_incremental_updates,
        structural_rules.struct_xmp_info_author_mismatch,
        structural_rules.struct_encrypted,
    } == set(structural_rules.RULES)
