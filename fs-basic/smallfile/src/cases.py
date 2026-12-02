"""Case definitions for `fs-basic/smallfile` (#223)."""

from __future__ import annotations

from dataclasses import dataclass
import re

COMMON_FLAGS = (
    "--threads 2 --files 256 --file-size 4 --record-size 4 "
    "--files-per-dir 64 --dirs-per-dir 4 --file-size-distribution fixed "
    "--same-dir N --hash-into-dirs N --stonewall N --finish Y --fsync N "
    "--verify-read N --response-times N --incompressible N --verbose N "
    "--pause 0 --auto-pause N --cleanup-delay-usec-per-file 0"
)


@dataclass(frozen=True)
class SmallfileCase:
    case: str
    operation: str
    starts_empty: bool
    command: str
    budget_s: float = 15.0


def build_cases() -> list[SmallfileCase]:
    rows: list[SmallfileCase] = []
    for cid, op, empty in (
        ("L01", "create", True),
        ("L02", "read", False),
        ("L03", "stat", False),
        ("L04", "rename", False),
        ("L05", "delete", False),
    ):
        prefix = "mkdir -p \"$PWD/smallfile-data\" && " if empty else ""
        cmd = (
            f"{prefix}python3 /opt/layerfs-bench/smallfile/smallfile_cli.py "
            f"--operation {op} {COMMON_FLAGS} --top \"$PWD/smallfile-data\""
        )
        rows.append(SmallfileCase(cid, op, empty, cmd, budget_s=15.0))
    return rows


def parse_smallfile_figures(stdout: str, stderr: str) -> list[tuple[str, str]]:
    text = stdout + "\n" + stderr
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s+files\s+per\s+sec", text, re.IGNORECASE)
    if m:
        return [("smallfile files/s", f"{float(m.group(1)):.1f} files/s")]
    m2 = re.search(r"files/sec\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)", text, re.IGNORECASE)
    if m2:
        return [("smallfile files/s", f"{float(m2.group(1)):.1f} files/s")]
    return []
