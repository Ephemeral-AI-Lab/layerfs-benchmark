"""Case definitions for `fs-workspace-one-shot/tiny-files-write` (#219)."""

from __future__ import annotations

from dataclasses import dataclass
import shlex


@dataclass(frozen=True)
class TinyWriteCase:
    case: str
    size_label: str
    file_count: int
    starts_empty: bool
    operation: str
    command: str
    budget_s: float
    prep_budget_s: float


def _t5_create_command(file_count: int) -> str:
    py = (
        "import os, random\n"
        f"n = {file_count}\n"
        "rng = random.Random(1)\n"
        "alpha = b'abcdefghijklmnopqrstuvwxyz0123456789 \\n'\n"
        "tpl = bytes(rng.choice(alpha) for _ in range(4096)) * 2\n"
        "for d in range((n + 99) // 100):\n"
        "    os.makedirs(f'd{d}', exist_ok=True)\n"
        "for i in range(n):\n"
        "    sz = (i * 37) % 4097\n"
        "    off = (i * 13) % 4096\n"
        "    with open(f'd{i // 100}/f{i % 100}', 'wb') as fh:\n"
        "        if sz:\n"
        "            fh.write(tpl[off:off + sz])\n"
    )
    return f"python3 -c {shlex.quote(py)}"


def build_cases() -> list[TinyWriteCase]:
    rows: list[TinyWriteCase] = []
    # T4: change 10 files across 1k, 10k, 100k
    for label, count, budget_s, prep_s in (
        ("1k", 1_000, 15.0, 25.0),
        ("10k", 10_000, 15.0, 60.0),
        ("100k", 100_000, 25.0, 300.0),
    ):
        rows.append(
            TinyWriteCase(
                case="T4",
                size_label=label,
                file_count=count,
                starts_empty=False,
                operation="Change 10 files",
                command="for i in 0 1 2 3 4 5 6 7 8 9; do echo x >> d0/f$i; done",
                budget_s=budget_s,
                prep_budget_s=prep_s,
            )
        )
    # T5: create the tree in an empty Workspace (1k, 10k)
    for label, count, budget_s in (("1k", 1_000, 15.0), ("10k", 10_000, 25.0)):
        rows.append(
            TinyWriteCase(
                case="T5",
                size_label=label,
                file_count=count,
                starts_empty=True,
                operation="Create the tree in an empty Workspace",
                command=_t5_create_command(count),
                budget_s=budget_s,
                prep_budget_s=25.0,
            )
        )
    # T6: delete every file across 1k, 10k, 100k
    for label, count, budget_s, prep_s in (
        ("1k", 1_000, 15.0, 25.0),
        ("10k", 10_000, 15.0, 60.0),
        ("100k", 100_000, 25.0, 300.0),
    ):
        rows.append(
            TinyWriteCase(
                case="T6",
                size_label=label,
                file_count=count,
                starts_empty=False,
                operation="Delete every file",
                command="find . -type f -delete",
                budget_s=budget_s,
                prep_budget_s=prep_s,
            )
        )
    return rows
