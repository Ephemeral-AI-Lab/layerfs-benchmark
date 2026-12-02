"""Case definitions for `fs-store-calls/file-writes` (#222)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FileWriteCase:
    case: str
    call_display: str
    size_label: str = "10k"
    budget_s: float = 15.0
    prep_budget_s: float = 120.0


def build_cases() -> list[FileWriteCase]:
    return [
        FileWriteCase("FW1", "file write s/p lane /new.txt (4 KiB stdin)"),
        FileWriteCase("FW2", "file edit s/p lane /d000/f001.py --old-string S --new-string S2"),
        FileWriteCase("FW3", "file edit s/p lane /big.txt --old-string S --new-string S2"),
        FileWriteCase("FW4", "file rm s/p lane /d000/f001.py"),
        FileWriteCase("FW5", "file rm s/p lane /bulk --recursive"),
        FileWriteCase("FW6", "file mkdir s/p lane /p1/.../p50"),
        FileWriteCase("FW7", "file mv s/p lane /d000/f001.py /d000/f001_moved.py"),
        FileWriteCase("FW8", "file mv s/p lane /bulk /bulk2"),
        FileWriteCase("FW9", "file cp s/p lane /bulk /bulk3"),
        FileWriteCase("FW10", "file apply s/p lane --from changes.json (100 changes)"),
    ]
