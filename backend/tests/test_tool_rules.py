from __future__ import annotations

from app.models import ExtractedMetadata, Severity
from app.rules import tool_rules


def _meta(**kwargs) -> ExtractedMetadata:
    base = dict(file_name="x.pdf", file_size_bytes=100)
    base.update(kwargs)
    return ExtractedMetadata(**base)


def test_preview_as_producer_triggers_low():
    m = _meta(producer="Apple Preview 15.0")
    f = tool_rules.tool_editor_in_producer(m)
    assert f is not None
    assert f.severity == Severity.LOW
    assert "Apple Preview" in f.title


def test_microsoft_word_producer_does_not_trigger():
    m = _meta(producer="Microsoft® Word 2021")
    assert tool_rules.tool_editor_in_producer(m) is None


def test_canva_creator_triggers():
    m = _meta(creator="Canva")
    f = tool_rules.tool_editor_in_creator(m)
    assert f is not None


def test_mismatch_triggers_when_creator_and_producer_differ():
    m = _meta(creator="Microsoft Word", producer="Adobe Acrobat")
    f = tool_rules.tool_creator_producer_mismatch(m)
    assert f is not None


def test_mismatch_does_not_trigger_when_same_family():
    m = _meta(creator="Microsoft Word", producer="Microsoft Word 2019")
    assert tool_rules.tool_creator_producer_mismatch(m) is None


def test_mismatch_does_not_trigger_when_one_missing():
    m = _meta(creator="Microsoft Word")
    assert tool_rules.tool_creator_producer_mismatch(m) is None


def test_mismatch_does_not_crash_on_whitespace_only_strings():
    # Truthiness lets whitespace-only strings past the initial guard. The
    # rule must still return cleanly rather than raise IndexError.
    m = _meta(creator="   ", producer="   ")
    assert tool_rules.tool_creator_producer_mismatch(m) is None
    m = _meta(creator="Microsoft Word", producer="   ")
    assert tool_rules.tool_creator_producer_mismatch(m) is None


def test_same_vendor_different_tool_does_not_trigger():
    # First-token heuristic intentionally treats same-vendor pairs as the same
    # family ("Adobe Acrobat" vs "Adobe Illustrator"). Pin this documented
    # behavior so a future change has to update the test deliberately.
    m = _meta(creator="Adobe Acrobat", producer="Adobe Illustrator")
    assert tool_rules.tool_creator_producer_mismatch(m) is None


def test_explanations_are_hedged():
    m = _meta(producer="Apple Preview")
    f = tool_rules.tool_editor_in_producer(m)
    text = f.explanation.lower()
    assert "normal" in text or "routine" in text or "not by itself" in text or "weak" in text
    for banned in ("fraud", "forgery", "tampered", "evidence of"):
        assert banned not in text


def test_rules_export_list_includes_every_rule():
    assert {
        tool_rules.tool_creator_producer_mismatch,
        tool_rules.tool_editor_in_producer,
        tool_rules.tool_editor_in_creator,
    } == set(tool_rules.RULES)
