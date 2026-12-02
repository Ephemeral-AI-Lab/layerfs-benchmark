"""Case definitions for `fs-basic/fio` (#223)."""

from __future__ import annotations

from dataclasses import dataclass
import json

COMMON_FLAGS = (
    "--name=bench --output-format=json --eta=never --filename=fio.data "
    "--ioengine=sync --iodepth=1 --numjobs=1 --thread=1 --direct=0 "
    "--loops=1 --time_based=0 --ramp_time=0 --pre_read=0 --fallocate=none"
)


@dataclass(frozen=True)
class FioCase:
    case: str
    size_label: str
    rw: str
    bs: str
    size_str: str
    seed_bytes: int  # 0 means starts empty
    command: str
    budget_s: float = 15.0


def build_cases() -> list[FioCase]:
    specs = (
        ("F01", "1M write 64M", "write", "1M", "64M", 0),
        ("F02", "1M read 64M", "read", "1M", "64M", 64 * 1024 * 1024),
        ("F03", "4k randwrite 8M", "randwrite", "4k", "8M", 0),
        ("F04", "4k randread 8M", "randread", "4k", "8M", 8 * 1024 * 1024),
    )
    rows: list[FioCase] = []
    for cid, label, rw, bs, sz, seed_b in specs:
        cmd = f"/opt/layerfs-bench/bin/fio {COMMON_FLAGS} --rw={rw} --bs={bs} --size={sz} --io_size={sz}"
        rows.append(FioCase(cid, label, rw, bs, sz, seed_b, cmd, budget_s=15.0))
    return rows


def parse_fio_figures(stdout: str, stderr: str) -> list[tuple[str, str]]:
    start = stdout.find("{")
    if start < 0:
        return []
    try:
        data = json.loads(stdout[start:])
    except json.JSONDecodeError:
        return []
    jobs = data.get("jobs") or []
    if not jobs:
        return []
    job = jobs[0]
    figs: list[tuple[str, str]] = []
    for direction in ("read", "write"):
        sec = job.get(direction) or {}
        if sec.get("io_bytes", 0) > 0:
            bw_mib = float(sec.get("bw_bytes", 0.0)) / (1024.0 * 1024.0)
            iops = float(sec.get("iops", 0.0))
            figs.append((f"fio {direction} MiB/s", f"{bw_mib:.1f} MiB/s"))
            figs.append((f"fio {direction} IOPS", f"{iops:.1f} IOPS"))
    return figs
