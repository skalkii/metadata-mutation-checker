"""Scoring boundary tests — these are the contract the spec calls out
explicitly: weak signals must not stack into High risk."""

from __future__ import annotations

import pytest

from app.models import Finding, RiskLevel, Severity
from app.scoring import compute_risk_score, risk_level


def f(severity: Severity, confidence: float, rule_id: str = "X") -> Finding:
    return Finding(
        rule_id=rule_id,
        title="t",
        severity=severity,
        confidence=confidence,
        explanation="signal",
        simple_explanation="signal in plain language",
        category="date",
    )


def test_empty_findings_score_zero():
    assert compute_risk_score([]) == 0
    assert risk_level(0) == RiskLevel.LOW


def test_single_low_finding_stays_low():
    # Mirrors MISSING_AUTHOR (Low, 0.3): ceiling 6 * 0.3 = 1.8.
    score = compute_risk_score([f(Severity.LOW, 0.3, "MISSING_AUTHOR")])
    assert score <= 30
    assert risk_level(score) == RiskLevel.LOW


def test_three_lows_still_low_decay_works():
    score = compute_risk_score([
        f(Severity.LOW, 0.5),
        f(Severity.LOW, 0.5),
        f(Severity.LOW, 0.5),
    ])
    assert risk_level(score) == RiskLevel.LOW


@pytest.mark.parametrize("count", [4, 6, 10])
def test_any_count_of_lows_only_cannot_reach_medium(count):
    # Critical assertion from the spec.
    score = compute_risk_score([f(Severity.LOW, 1.0) for _ in range(count)])
    assert risk_level(score) == RiskLevel.LOW, (
        f"{count} maximum-confidence Lows produced score {score}, which is not Low"
    )


def test_single_high_lands_near_top_of_low_or_bottom_of_medium():
    # 35 * 0.85 = 29.75 -> ~30, top of Low.
    score = compute_risk_score([f(Severity.HIGH, 0.85)])
    assert score in range(25, 36)


def test_two_mediums_and_one_low_compound_to_medium():
    # Mirrors a realistic combination: two Medium-confidence-0.7 rules
    # (e.g., MISSING_ALL_METADATA + STRUCT_INCREMENTAL_UPDATES) plus a Low.
    score = compute_risk_score([
        f(Severity.MEDIUM, 0.7),
        f(Severity.MEDIUM, 0.7),
        f(Severity.LOW, 0.5),
    ])
    assert risk_level(score) == RiskLevel.MEDIUM, (
        f"Two realistic Mediums + one Low produced {score}, expected Medium"
    )


def test_marginal_medium_combo_stays_at_low_boundary():
    # Weaker Mediums (0.6 confidence) plus a Low should stay just inside Low —
    # the system stays conservative when signals are individually weaker.
    score = compute_risk_score([
        f(Severity.MEDIUM, 0.6),
        f(Severity.MEDIUM, 0.6),
        f(Severity.LOW, 0.4),
    ])
    assert risk_level(score) == RiskLevel.LOW


def test_multiple_high_findings_reach_high():
    score = compute_risk_score([
        f(Severity.HIGH, 0.85),
        f(Severity.HIGH, 0.85),
        f(Severity.MEDIUM, 0.7),
    ])
    assert risk_level(score) == RiskLevel.HIGH


def test_score_clamped_to_100():
    score = compute_risk_score([f(Severity.HIGH, 1.0) for _ in range(10)])
    assert score == 100


def test_risk_level_thresholds():
    assert risk_level(0) == RiskLevel.LOW
    assert risk_level(30) == RiskLevel.LOW
    assert risk_level(31) == RiskLevel.MEDIUM
    assert risk_level(65) == RiskLevel.MEDIUM
    assert risk_level(66) == RiskLevel.HIGH
    assert risk_level(100) == RiskLevel.HIGH
