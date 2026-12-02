"""Case definitions for `fs-storage/deltas` (#221)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeltasCase:
    case: str
    default_route: str
    commits: int
    description: str


def build_cases() -> list[DeltasCase]:
    return [
        DeltasCase("M03", "file", 21, "100 text files (16-64 KiB), 20 Commits changing 1% of lines: write in place"),
        DeltasCase("M04", "file", 21, "same as M03: write to temp path then mv over file"),
        DeltasCase("M05", "file", 21, "same as M03: write at new path then rm old path"),
        DeltasCase("M06", "workspace", 6, "64 MiB random file: 5 in-place edits (insert start/mid, overwrite 4 KiB, append 1 MiB, delete first byte)"),
        DeltasCase("M08", "workspace", 12, "33,542,144 B SQLite DB: 10 Commits updating 1% of rows then VACUUM"),
    ]
