"""Case definitions for `fs-storage/dedupe` (#221)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DedupeCase:
    case: str
    route: str
    commits: int
    description: str


def build_cases() -> list[DedupeCase]:
    return [
        DedupeCase("M02", "workspace", 2, "50,000,000 B tree then `cp -r` to 10 new paths"),
        DedupeCase("M09-10p", "init", 10, "S1 node_modules as 10 projects in one Store"),
        DedupeCase("M09-1p", "init", 1, "S1 node_modules as 1 project alone (×10 reference)"),
    ]
