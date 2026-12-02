"""Case definitions for `fs-workspace-lifecycle/repeat-cycles` (#220)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RepeatCyclesCase:
    case: str
    cycles: int
    keep_open: bool
    budget_s: float
    prep_budget_s: float = 60.0


def build_cases() -> list[RepeatCyclesCase]:
    return [
        RepeatCyclesCase("W1", cycles=20, keep_open=False, budget_s=25.0),
        RepeatCyclesCase("W2", cycles=20, keep_open=True, budget_s=15.0),
    ]
