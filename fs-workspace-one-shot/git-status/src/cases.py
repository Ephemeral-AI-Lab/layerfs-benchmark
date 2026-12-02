"""Case definitions for `fs-workspace-one-shot/git-status` (#219)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GitStatusCase:
    case: str
    size_label: str
    file_count: int
    command: str
    budget_s: float
    prep_budget_s: float


def build_cases() -> list[GitStatusCase]:
    return [
        GitStatusCase("T7", "1k", 1_000, "git status --porcelain", 15.0, 25.0),
        GitStatusCase("T7", "10k", 10_000, "git status --porcelain", 15.0, 60.0),
        GitStatusCase("T7", "100k", 100_000, "git status --porcelain", 25.0, 300.0),
    ]
