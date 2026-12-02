"""Case definitions for `fs-workspace-one-shot/tiny-files-read` (#219)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TinyReadCase:
    case: str
    size_label: str
    file_count: int
    operation: str
    command: str
    budget_s: float
    prep_budget_s: float


SIZES: tuple[tuple[str, int, float, float], ...] = (
    ("1k", 1_000, 15.0, 25.0),
    ("10k", 10_000, 15.0, 60.0),
    ("100k", 100_000, 25.0, 300.0),
)

_OPS: tuple[tuple[str, str, str], ...] = (
    ("T1", "Stat every file", "find . -type f -print0 | xargs -0 stat > /dev/null"),
    ("T2", "Read every file", "find . -type f -print0 | xargs -0 cat > /dev/null"),
    ("T3", "Walk the tree", "du -s . && find . | wc -l"),
)


def build_cases() -> list[TinyReadCase]:
    rows: list[TinyReadCase] = []
    for case_id, op, cmd in _OPS:
        for size_label, file_count, budget_s, prep_s in SIZES:
            rows.append(
                TinyReadCase(
                    case=case_id,
                    size_label=size_label,
                    file_count=file_count,
                    operation=op,
                    command=cmd,
                    budget_s=budget_s,
                    prep_budget_s=prep_s,
                )
            )
    return rows
