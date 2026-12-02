"""Case definitions for `fs-store-calls/history-reads` (#222)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HistoryReadCase:
    case: str
    size_label: str
    depth: int
    call_template: str
    paged: bool
    expected: str
    budget_s: float = 15.0
    prep_budget_s: float = 60.0


EXPECTED_BY_CASE: dict[str, str] = {
    "H3": "grows with D, no faster",
    "H4": "grows with files changed, not with D",
    "H5": "grows with hot file edits only",
    "H6": "flat",
    "H7": "flat",
    "H8": "grows with hot file edits only",
}

_SPECS: tuple[tuple[str, str, bool], ...] = (
    ("H3", "commit list s/p lane", True),
    ("H4", "commit diff s/p lane --from <first>", True),
    ("H5", "file history s/p lane <hot file>", True),
    ("H6", "file read s/p lane <file> --at <first>", False),
    ("H7", "commit get s/p <first>", False),
    ("H8", "file blame s/p lane <hot file>", False),
)

DEPTHS: tuple[tuple[str, int, float], ...] = (
    ("D=10", 10, 60.0),
    ("D=100", 100, 120.0),
    ("D=1000", 1_000, 300.0),
)


def build_cases() -> list[HistoryReadCase]:
    rows: list[HistoryReadCase] = []
    for cid, tpl, paged in _SPECS:
        for label, depth, prep_s in DEPTHS:
            rows.append(
                HistoryReadCase(
                    case=cid,
                    size_label=label,
                    depth=depth,
                    call_template=tpl,
                    paged=paged,
                    expected=EXPECTED_BY_CASE[cid],
                    budget_s=15.0,
                    prep_budget_s=prep_s,
                )
            )
    return rows
