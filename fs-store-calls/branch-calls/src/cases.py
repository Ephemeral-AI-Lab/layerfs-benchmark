"""Case definitions for `fs-store-calls/branch-calls` (#222)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BranchCallCase:
    case: str
    size_label: str
    branch_count: int
    call_template: str
    paged: bool
    expected: str
    budget_s: float = 15.0
    prep_budget_s: float = 60.0


EXPECTED_BY_CASE: dict[str, str] = {
    "B1": "flat",
    "B3": "flat",
    "B5": "grows with N only",
    "B6": "flat",
    "B7": "flat",
}

_SPECS: tuple[tuple[str, str, bool], ...] = (
    ("B1", "branch fork s/p new main", False),
    ("B3", "branch publish s/p b1", False),
    ("B5", "branch list s/p", True),
    ("B6", "branch remove s/p b2", False),
    ("B7", "branch get s/p b1", False),
)

COUNTS: tuple[tuple[str, int, float], ...] = (
    ("N=1", 1, 60.0),
    ("N=100", 100, 120.0),
    ("N=1000", 1_000, 300.0),
)


def build_cases() -> list[BranchCallCase]:
    rows: list[BranchCallCase] = []
    for cid, tpl, paged in _SPECS:
        for label, count, prep_s in COUNTS:
            rows.append(
                BranchCallCase(
                    case=cid,
                    size_label=label,
                    branch_count=count,
                    call_template=tpl,
                    paged=paged,
                    expected=EXPECTED_BY_CASE[cid],
                    budget_s=15.0,
                    prep_budget_s=prep_s,
                )
            )
    return rows
