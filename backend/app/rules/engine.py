"""Rule engine — aggregates rule callables and runs them defensively.

The engine knows nothing about what any individual rule checks; rules are
plain ``(metadata) -> Finding | None`` callables registered in their module's
``RULES`` list. This keeps engine logic small and lets new rule modules
slot in without touching the engine (Open/Closed)."""

from __future__ import annotations

import logging
from typing import Sequence

from app.models import ExtractedMetadata, Finding, RuleFn
from app.rules import date_rules, missing_rules, structural_rules, tool_rules

logger = logging.getLogger(__name__)

ALL_RULES: list[RuleFn] = [
    *date_rules.RULES,
    *tool_rules.RULES,
    *structural_rules.RULES,
    *missing_rules.RULES,
]


def run_rules(
    metadata: ExtractedMetadata,
    rules: Sequence[RuleFn] | None = None,
) -> list[Finding]:
    """Run each rule against ``metadata`` and collect non-None Findings.

    A buggy or exception-raising rule does not bring the whole report down —
    we log and continue. This is a deliberate safety property: producing a
    partial report is more useful to the reviewer than producing none.
    """
    findings: list[Finding] = []
    for rule in rules if rules is not None else ALL_RULES:
        try:
            result = rule(metadata)
        except Exception:  # noqa: BLE001 — defensive by design
            logger.exception(
                "Rule %s raised on %s; skipping",
                getattr(rule, "__name__", rule),
                metadata.file_name,
            )
            continue
        if result is not None:
            findings.append(result)
    return findings
