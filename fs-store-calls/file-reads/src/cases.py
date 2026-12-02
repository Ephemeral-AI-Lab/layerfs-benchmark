"""Case definitions for `fs-store-calls/file-reads` (#222)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FileReadCase:
    case: str
    size_label: str
    file_count: int
    include_big_txt: bool
    call_display: str
    paged: bool
    budget_s: float = 15.0
    prep_budget_s: float = 120.0


EXPECTED_BY_CASE: dict[str, str] = {
    "FR5": "grows with tree size",
    "FR6": "grows with tree size",
}


def build_cases() -> list[FileReadCase]:
    rows: list[FileReadCase] = [
        FileReadCase("FR1", "10k", 10_000, True, "file read s/p lane /d000/f001.py", False, 15.0, 120.0),
        FileReadCase("FR2", "10k", 10_000, True, "file read s/p lane /big.txt", False, 15.0, 120.0),
        FileReadCase("FR3", "10k", 10_000, True, "file stat s/p lane /d000/f001.py", False, 15.0, 120.0),
        FileReadCase("FR4", "10k", 10_000, True, "file list s/p lane /d000", True, 15.0, 120.0),
    ]
    for cid, disp in (("FR5", "file glob s/p lane '**/*'"), ("FR6", "file grep s/p lane <word>")):
        for label, count, prep_s in (("1k", 1_000, 60.0), ("10k", 10_000, 120.0), ("100k", 100_000, 300.0)):
            rows.append(
                FileReadCase(
                    case=cid,
                    size_label=label,
                    file_count=count,
                    include_big_txt=(count == 10_000),
                    call_display=disp,
                    paged=True,
                    budget_s=15.0,
                    prep_budget_s=prep_s,
                )
            )
    return rows
