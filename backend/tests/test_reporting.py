"""The tone of these strings is graded by the spec — automate the tone check."""

from __future__ import annotations

import pytest

from app.models import Finding, RiskLevel, Severity
from app.reporting import build_recommended_action, build_summary

BANNED_WORDS = ("fraud", "forgery", "tampered", "forged", "evidence of")
HEDGE_WORDS = (
    "may",
    "do not",
    "not by themselves",
    "warrants",
    "warrant",
    "consider",
    "review",
    "appears",
    "common",
    "weak",
)


def _f() -> Finding:
    return Finding(
        rule_id="X", title="t", severity=Severity.LOW,
        confidence=0.5, explanation="x", simple_explanation="x",
        category="date",
    )


@pytest.mark.parametrize("level", [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH])
def test_summary_for_level_is_non_empty(level):
    s = build_summary(level, [_f()])
    assert s.strip()


def test_summary_with_no_findings_says_so():
    s = build_summary(RiskLevel.LOW, [])
    assert "no notable" in s.lower() or "no indicators" in s.lower() or "no metadata" in s.lower()


@pytest.mark.parametrize("level", [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH])
def test_summary_avoids_accusatory_language(level):
    s = build_summary(level, [_f()]).lower()
    for banned in BANNED_WORDS:
        assert banned not in s, f"banned word '{banned}' appeared in level={level}"


@pytest.mark.parametrize("level", [RiskLevel.MEDIUM, RiskLevel.HIGH])
def test_summary_contains_hedging_at_meaningful_levels(level):
    s = build_summary(level, [_f()]).lower()
    assert any(h in s for h in HEDGE_WORDS), (
        f"level={level} summary lacks hedging language: {s!r}"
    )


@pytest.mark.parametrize("level", [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH])
def test_recommended_action_is_non_empty_and_calm(level):
    s = build_recommended_action(level)
    assert s.strip()
    for banned in BANNED_WORDS:
        assert banned not in s.lower()


def test_recommended_action_low_minimal():
    s = build_recommended_action(RiskLevel.LOW).lower()
    assert "no action" in s or "standard" in s


def test_recommended_action_high_advises_inspection():
    s = build_recommended_action(RiskLevel.HIGH).lower()
    assert "inspect" in s or "manual" in s.replace("manually", "manual")
