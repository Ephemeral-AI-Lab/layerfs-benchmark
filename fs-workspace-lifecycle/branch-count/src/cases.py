"""Case definitions for `fs-workspace-lifecycle/branch-count` (#220)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BranchCountCase:
    case: str
    size_label: str
    branch_count: int
    run_exec_commit: bool
    budget_s: float = 15.0
    prep_budget_s: float = 60.0


COUNTS: tuple[tuple[str, int, float], ...] = (
    ("N=1", 1, 60.0),
    ("N=100", 100, 120.0),
    ("N=1000", 1_000, 300.0),
)


def build_cases() -> list[BranchCountCase]:
    rows: list[BranchCountCase] = []
    for case_id, run_ec in (("B2", True), ("B4", False)):
        for label, count, prep_s in COUNTS:
            rows.append(
                BranchCountCase(
                    case=case_id,
                    size_label=label,
                    branch_count=count,
                    run_exec_commit=run_ec,
                    budget_s=15.0,
                    prep_budget_s=prep_s,
                )
            )
    return rows
