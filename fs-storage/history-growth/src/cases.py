"""Case definitions for `fs-storage/history-growth` (#221)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HistoryGrowthCase:
    case: str
    route: str
    branches: int
    commits_per_branch: int
    same_commit: bool = False


def build_cases() -> list[HistoryGrowthCase]:
    return [
        HistoryGrowthCase("H01", "file", branches=1, commits_per_branch=100, same_commit=False),
        HistoryGrowthCase("H02", "file", branches=20, commits_per_branch=5, same_commit=False),
        HistoryGrowthCase("H03", "file", branches=20, commits_per_branch=1, same_commit=True),
    ]
