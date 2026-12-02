"""Case definitions for `fs-basic/mdtest` (#223)."""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class MdtestCase:
    case: str
    size_label: str
    command: str
    budget_s: float = 15.0


def build_cases() -> list[MdtestCase]:
    base = (
        "OMPI_ALLOW_RUN_AS_ROOT=1 OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1 "
        "mpirun --host localhost:1 --map-by slot --bind-to none -np 1 "
        "/opt/layerfs-bench/bin/mdtest -a POSIX {flag} -n 512 -i 1 -C -T -r -w 0 -e 0 -z 0 -b 1 -d mdtest-data"
    )
    return [
        MdtestCase("M01", "512 files", base.format(flag="-F"), budget_s=15.0),
        MdtestCase("M02", "512 dirs", base.format(flag="-D"), budget_s=15.0),
    ]


def parse_mdtest_figures(stdout: str, stderr: str) -> list[tuple[str, str]]:
    text = stdout + "\n" + stderr
    figs: list[tuple[str, str]] = []
    for label in (
        "File creation",
        "File stat",
        "File removal",
        "Directory creation",
        "Directory stat",
        "Directory removal",
    ):
        # Line format (mdtest 4.1.0): `   File creation               27869.130      27869.130      27869.130          0.000`
        m = re.search(rf"{re.escape(label)}\s*:?\s+([0-9.]+)\s+([0-9.]+)\s+([0-9.]+)", text)
        if m:
            figs.append((f"{label} ops/s", f"{float(m.group(3)):.1f} ops/s"))
    return figs
