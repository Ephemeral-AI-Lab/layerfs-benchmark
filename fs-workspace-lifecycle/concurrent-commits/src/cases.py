"""Case definitions for `fs-workspace-lifecycle/concurrent-commits` (#220)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ConcurrentCommitsCase:
    case: str
    k: int
    budget_s: float = 15.0
    prep_budget_s: float = 60.0


def build_cases() -> list[ConcurrentCommitsCase]:
    return [
        ConcurrentCommitsCase("W3", k=2),
        ConcurrentCommitsCase("W3", k=4),
        ConcurrentCommitsCase("W3", k=8),
    ]
