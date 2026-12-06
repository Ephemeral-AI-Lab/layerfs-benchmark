"""What a report pins: tool versions and sources, the image, kernel, disk and load."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess


def _out(argv: list[str]) -> str:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"unavailable: {exc}"


def _sha256(path: str | None) -> str:
    if not path:
        return "missing"
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def identity(work: Path) -> dict:
    df = _out(["df", "-T", "-B1", str(work)]).splitlines()
    mem = {}
    for line in Path("/proc/meminfo").read_text().splitlines()[:3]:
        k, v = line.split(":", 1)
        mem[k] = v.strip()
    return {
        "image": os.environ.get("BENCH_IMAGE", "unset"),
        "layerfs_source": os.environ.get("LAYERFS_SOURCE", "unset"),
        "deltabox_source": os.environ.get("DELTABOX_SOURCE", "unset"),
        "layerfs_version": _out(["layerfs", "--version"]),
        "layerfs_sha256": _sha256(shutil.which("layerfs")),
        "layerfs_daemon_sha256": _sha256(shutil.which("layerfs-daemon")),
        "deltabox_version": _out(["deltabox", "--version"]),
        "deltabox_sha256": _sha256(shutil.which("deltabox")),
        "git_version": _out(["git", "--version"]),
        "python": platform.python_version(),
        "kernel": platform.release(),
        "machine": platform.machine(),
        "cpus": os.cpu_count(),
        "memory": mem,
        "work_fs": df[-1] if df else "unknown",
        "loadavg_start": Path("/proc/loadavg").read_text().strip(),
        "user": _out(["id"]),
    }
