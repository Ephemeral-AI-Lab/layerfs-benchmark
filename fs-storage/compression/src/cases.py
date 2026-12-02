"""Case definitions for `fs-storage/compression` (#221)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompressionCase:
    case: str
    route: str
    commits: int
    description: str


def build_cases() -> list[CompressionCase]:
    return [
        CompressionCase("M01", "file", 1, "one `apply` writing 10,000 files of 0-4,096 B in 100 directories"),
        CompressionCase("M07", "file", 3, "`file write` of 64 MiB random, 64 MiB zeros, and 64 MiB generated text"),
        CompressionCase("M10", "file", 7, "`file write` of ~32 MiB each across 7 data types (click .py, min.js, json, jsonl, sqlite, zip, random)"),
    ]
