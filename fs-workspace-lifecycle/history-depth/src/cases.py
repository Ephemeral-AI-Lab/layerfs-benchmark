"""Case definitions for `fs-workspace-lifecycle/history-depth` (#220)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HistoryDepthCase:
    case: str
    size_label: str
    depth: int
    run_exec_commit: bool
    budget_s: float = 15.0
    prep_budget_s: float = 60.0


DEPTHS: tuple[tuple[str, int, float], ...] = (
    ("D=10", 10, 60.0),
    ("D=100", 100, 120.0),
    ("D=1000", 1_000, 300.0),
)


def build_cases() -> list[HistoryDepthCase]:
    rows: list[HistoryDepthCase] = []
    for case_id, run_ec in (("H1", True), ("H2", False)):
        for label, depth, prep_s in DEPTHS:
            rows.append(
                HistoryDepthCase(
                    case=case_id,
                    size_label=label,
                    depth=depth,
                    run_exec_commit=run_ec,
                    budget_s=15.0,
                    prep_budget_s=prep_s,
                )
            )
    return rows
