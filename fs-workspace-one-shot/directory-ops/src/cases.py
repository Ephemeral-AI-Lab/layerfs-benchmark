"""Case definitions for `fs-workspace-one-shot/directory-ops` (#219)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DirectoryOpsCase:
    case: str
    size_label: str
    starts_empty: bool
    operation: str
    command: str
    budget_s: float = 15.0
    prep_budget_s: float = 60.0


def _deep_path_50() -> str:
    return "/".join(f"p{i}" for i in range(1, 51))


def build_cases() -> list[DirectoryOpsCase]:
    deep = _deep_path_50()
    return [
        DirectoryOpsCase(
            case="N1",
            size_label="10k files",
            starts_empty=False,
            operation="Rename a large directory",
            command="mv tree tree2",
            budget_s=15.0,
            prep_budget_s=60.0,
        ),
        DirectoryOpsCase(
            case="N2",
            size_label="10k files",
            starts_empty=False,
            operation="Delete a large directory",
            command="rm -rf tree",
            budget_s=15.0,
            prep_budget_s=60.0,
        ),
        DirectoryOpsCase(
            case="N3",
            size_label="50 levels",
            starts_empty=True,
            operation="Build a deep path",
            command=f"mkdir -p {deep} && dd if=/dev/zero of={deep}/leaf.bin bs=4096 count=1 status=none",
            budget_s=15.0,
            prep_budget_s=25.0,
        ),
    ]
