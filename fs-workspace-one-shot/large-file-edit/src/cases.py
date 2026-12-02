"""Case definitions for `fs-workspace-one-shot/large-file-edit` (#219)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LargeFileCase:
    case: str
    size_label: str
    size_bytes: int
    operation: str
    command: str
    budget_s: float = 15.0
    prep_budget_s: float = 120.0


SIZES: tuple[tuple[str, int], ...] = (
    ("1 MiB", 1_048_576),
    ("100 MiB", 104_857_600),
)

_OPERATIONS: tuple[tuple[str, str, str], ...] = (
    (
        "E1",
        "Overwrite 4 KiB in the middle",
        "dd if=patch of=big bs=4096 seek=$((SIZE/8192)) count=1 conv=notrunc",
    ),
    (
        "E2",
        "Append 4 KiB",
        "cat patch >> big",
    ),
    (
        "E3",
        "Insert 4 KiB in the middle, saved like an editor",
        "{ head -c $((SIZE/2)) big; cat patch; tail -c +$((SIZE/2+1)) big; } > big.tmp && mv big.tmp big",
    ),
    (
        "E4",
        "Delete 4 KiB in the middle, saved like an editor",
        "{ head -c $((SIZE/2)) big; tail -c +$((SIZE/2+4097)) big; } > big.tmp && mv big.tmp big",
    ),
    (
        "E5",
        "Truncate 4 KiB off the end",
        "truncate -s $((SIZE-4096)) big",
    ),
)


def build_cases() -> list[LargeFileCase]:
    rows: list[LargeFileCase] = []
    for case_id, op, cmd_tpl in _OPERATIONS:
        for size_label, size_bytes in SIZES:
            cmd = f"SIZE={size_bytes}; {cmd_tpl}"
            rows.append(
                LargeFileCase(
                    case=case_id,
                    size_label=size_label,
                    size_bytes=size_bytes,
                    operation=op,
                    command=cmd,
                    budget_s=15.0,
                    prep_budget_s=25.0 if size_bytes <= 1_048_576 else 120.0,
                )
            )
    return rows
