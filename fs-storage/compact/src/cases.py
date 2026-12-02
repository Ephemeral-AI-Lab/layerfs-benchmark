"""Case definitions for `fs-storage/compact` (#221)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompactCase:
    case: str
    total_branches: int
    remove_branches: int
    commits_per_branch: int = 5


def build_cases() -> list[CompactCase]:
    return [
        CompactCase("R1", total_branches=20, remove_branches=15, commits_per_branch=5),
        CompactCase("R2", total_branches=100, remove_branches=90, commits_per_branch=5),
    ]
