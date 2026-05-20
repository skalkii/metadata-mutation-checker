"""Risk scoring.

Design principle (from the spec): *the system should avoid marking a document
as high risk only because of weak metadata signals.* The scoring function is
the place that enforces that promise.

Mechanism:
  1. Each finding contributes ``severity_weight * confidence``.
  2. Contributions are sorted high-to-low and decayed (1.0, 0.7, 0.5, 0.35,
     0.2, then 0.15 thereafter). This makes the second weak signal worth less
     than the first; the fifth contributes almost nothing.
  3. A small compound bonus is added when two or three non-Low findings are
     present together — correlated mid-or-higher signals are meaningfully
     stronger than the sum of their isolated parts.
  4. Result clamped to 0–100.

Thresholds: Low ≤ 30, Medium 31–65, High ≥ 66."""

from __future__ import annotations

from app.models import Finding, RiskLevel, Severity

SEVERITY_WEIGHTS: dict[Severity, int] = {
    Severity.LOW: 6,
    Severity.MEDIUM: 18,
    Severity.HIGH: 35,
}

# Decay factors applied to contributions sorted highest-first. Anything past
# the table uses TAIL_FACTOR.
DECAY_SCHEDULE: tuple[float, ...] = (1.0, 0.7, 0.5, 0.35, 0.2)
TAIL_FACTOR: float = 0.15

# Compound bonuses encourage taking correlated signals seriously without
# letting low-severity stacks fake a high score.
COMPOUND_BONUS_TWO_NON_LOW: int = 8
COMPOUND_BONUS_THREE_NON_LOW: int = 7  # additive to the first bonus


def compute_risk_score(findings: list[Finding]) -> int:
    if not findings:
        return 0

    contributions = sorted(
        (SEVERITY_WEIGHTS[f.severity] * f.confidence for f in findings),
        reverse=True,
    )

    total = 0.0
    for index, contribution in enumerate(contributions):
        factor = DECAY_SCHEDULE[index] if index < len(DECAY_SCHEDULE) else TAIL_FACTOR
        total += contribution * factor

    non_low_count = sum(1 for f in findings if f.severity != Severity.LOW)
    if non_low_count >= 2:
        total += COMPOUND_BONUS_TWO_NON_LOW
    if non_low_count >= 3:
        total += COMPOUND_BONUS_THREE_NON_LOW

    return max(0, min(100, round(total)))


def risk_level(score: int) -> RiskLevel:
    if score <= 30:
        return RiskLevel.LOW
    if score <= 65:
        return RiskLevel.MEDIUM
    return RiskLevel.HIGH
