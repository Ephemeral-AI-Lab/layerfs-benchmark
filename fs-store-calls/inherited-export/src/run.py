#!/usr/bin/env python3
"""Runner for `fs-store-calls/inherited-export` (layerfs-project#407).

Measures branch-qualified single-file export of an inherited commit `T` across
child depths 1, 10, 100, and 1,000 using the public `layerfs` CLI only.
Records wall time, CPU time, peak RSS, `store.sqlite` byte deltas, block I/O
accounting, SHA-256 verification across all 80 positive exports, and the
`uncle` sibling negative control (verifying exit 125 and no destination file).
"""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import (
    DEPTHS,
    EXPECTED_SHA256,
    FIXTURE_BYTES,
    PAIRS_PER_DEPTH,
    fixture_payload,
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _store_files_bytes(store_dir: Path) -> int:
    total = 0
    for name in ("store.sqlite", "store.sqlite-wal", "store.sqlite-shm"):
        candidate = store_dir / name
        if candidate.is_file():
            total += candidate.stat().st_size
    return total


def _run_timed(cli: str, args: list[str], env: dict[str, str], stdin_bytes: bytes | None = None) -> dict:
    t0 = time.perf_counter_ns()
    proc = subprocess.Popen(
        [cli, *args],
        env=env,
        stdin=subprocess.PIPE if stdin_bytes is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if stdin_bytes is not None:
        assert proc.stdin is not None
        proc.stdin.write(stdin_bytes)
        proc.stdin.close()
    assert proc.stdout is not None and proc.stderr is not None
    out = proc.stdout.read()
    err = proc.stderr.read()
    proc.stdout.close()
    proc.stderr.close()
    _, status, ru = os.wait4(proc.pid, 0)
    t1 = time.perf_counter_ns()
    return {
        "rc": os.waitstatus_to_exitcode(status),
        "wall_ms": (t1 - t0) / 1e6,
        "cpu_ms": (ru.ru_utime + ru.ru_stime) * 1e3,
        "maxrss_kib": ru.ru_maxrss,
        "inblock": ru.ru_inblock,
        "oublock": ru.ru_oublock,
        "stdout": out.decode("utf-8", "replace"),
        "stderr": err.decode("utf-8", "replace"),
    }


def _must(cli: str, args: list[str], env: dict[str, str], stdin_bytes: bytes | None = None) -> dict:
    res = _run_timed(cli, args, env, stdin_bytes)
    if res["rc"] != 0:
        raise RuntimeError(
            f"command failed (exit {res['rc']}): {args}\nstdout: {res['stdout']}\nstderr: {res['stderr']}"
        )
    return res


def run_benchmark(cli: str, *, pairs: int, work_dir: Path, caller: str, machine: str) -> dict:
    ver = _must(cli, ["--version", "--json"], {**os.environ, "LAYERFS_CALLER": caller})
    result: dict = {
        "version": json.loads(ver["stdout"]),
        "cli_sha256": _sha256_file(Path(cli)),
        "expected_sha256": EXPECTED_SHA256,
        "fixture_bytes": FIXTURE_BYTES,
        "pairs_per_depth": pairs,
        "depths": {},
        "negative_control": None,
    }

    for depth in DEPTHS:
        droot = work_dir / f"d{depth}"
        lroot = droot / "home"
        src = droot / "src"
        src.mkdir(parents=True)
        (src / "timeline").write_bytes(fixture_payload(0))
        env = {
            **os.environ,
            "LAYERFS_ROOT": str(lroot),
            "LAYERFS_CALLER": caller,
        }
        try:
            _must(cli, ["home", "init"], env)
            _must(cli, ["store", "create", "p", "--machine", machine], env)
            _must(cli, ["project", "init", "p/demo", str(src)], env)
            _must(cli, ["branch", "fork", "p/demo", "origin", "main"], env)
            wr = _must(cli, ["file", "write", "p/demo", "origin", "/timeline", "--json"], env, fixture_payload(1))
            target_commit = json.loads(wr["stdout"])["commit"]
            _must(cli, ["branch", "fork", "p/demo", "child", "origin"], env)
            for idx in range(2, 2 + depth):
                _must(cli, ["file", "write", "p/demo", "child", "/timeline"], env, fixture_payload(idx))
            _must(cli, ["branch", "fork", "p/demo", "uncle", "main"], env)

            store_file = next(lroot.rglob("store.sqlite"))
            store_dir = store_file.parent

            rows: dict[str, list[dict]] = {"origin": [], "child": []}
            for pair in range(pairs):
                order = ("origin", "child") if pair % 2 == 0 else ("child", "origin")
                for arm in order:
                    out_path = droot / f"out-{arm}-{pair}"
                    before_b = _store_files_bytes(store_dir)
                    res = _run_timed(
                        cli,
                        ["project", "export", "p/demo", str(out_path), "--branch", arm, "--at", target_commit, "--path", "/timeline"],
                        env,
                    )
                    after_b = _store_files_bytes(store_dir)
                    if res["rc"] != 0:
                        raise RuntimeError(f"export failed depth={depth} arm={arm} pair={pair}: {res}")
                    got_sha = _sha256_file(out_path)
                    got_len = out_path.stat().st_size
                    if got_sha != EXPECTED_SHA256 or got_len != FIXTURE_BYTES:
                        raise RuntimeError(f"content mismatch depth={depth} arm={arm} pair={pair}: {got_sha} ({got_len} B)")
                    out_path.unlink()
                    rows[arm].append(
                        {
                            "pair": pair,
                            "wall_ms": round(res["wall_ms"], 3),
                            "cpu_ms": round(res["cpu_ms"], 3),
                            "maxrss_kib": res["maxrss_kib"],
                            "inblock": res["inblock"],
                            "oublock": res["oublock"],
                            "store_bytes_delta": after_b - before_b,
                        }
                    )

            def _summarize(items: list[dict]) -> dict:
                return {
                    "first_wall_ms": items[0]["wall_ms"],
                    "median_wall_ms": round(statistics.median(x["wall_ms"] for x in items), 3),
                    "min_wall_ms": round(min(x["wall_ms"] for x in items), 3),
                    "max_wall_ms": round(max(x["wall_ms"] for x in items), 3),
                    "median_cpu_ms": round(statistics.median(x["cpu_ms"] for x in items), 3),
                    "median_maxrss_kib": statistics.median(x["maxrss_kib"] for x in items),
                    "max_maxrss_kib": max(x["maxrss_kib"] for x in items),
                    "max_store_bytes_delta": max(x["store_bytes_delta"] for x in items),
                    "median_inblock": statistics.median(x["inblock"] for x in items),
                    "median_oublock": statistics.median(x["oublock"] for x in items),
                }

            result["depths"][str(depth)] = {
                "target_commit": target_commit,
                "origin": _summarize(rows["origin"]),
                "child": _summarize(rows["child"]),
            }

            if depth == DEPTHS[-1]:
                neg_out = droot / "out-uncle"
                neg = _run_timed(
                    cli,
                    ["project", "export", "p/demo", str(neg_out), "--branch", "uncle", "--at", target_commit, "--path", "/timeline"],
                    env,
                )
                if neg["rc"] != 125 or neg_out.exists():
                    raise RuntimeError(f"negative control failed: rc={neg['rc']} dest_exists={neg_out.exists()} stderr={neg['stderr']}")
                result["negative_control"] = {
                    "depth": depth,
                    "rc": neg["rc"],
                    "dest_exists": neg_out.exists(),
                    "stderr": neg["stderr"].strip(),
                    "wall_ms": round(neg["wall_ms"], 3),
                }
        finally:
            _run_timed(cli, ["machine", "stop", machine], env)
            shutil.rmtree(droot, ignore_errors=True)

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-store-calls/inherited-export (#407)")
    parser.add_argument("--cli", required=True, help="Absolute path to the layerfs CLI binary")
    parser.add_argument("--layerfs-commit", required=True, help="Full LayerFS git commit SHA")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--pairs", type=int, default=PAIRS_PER_DEPTH, help="Alternating pairs per depth")
    parser.add_argument("--caller", default="bench_inherited_export", help="LAYERFS_CALLER value")
    parser.add_argument("--machine", default="linux-host", help="Machine for SQLite Store")
    parser.add_argument("--json-out", help="Optional path to write raw summary JSON (local/ignored)")
    args = parser.parse_args(argv)

    cli = Path(args.cli)
    if not cli.is_absolute():
        raise SystemExit("--cli must be an absolute path")

    with tempfile.TemporaryDirectory(prefix="layerfs-bench-407-") as tmp:
        result = run_benchmark(str(cli), pairs=args.pairs, work_dir=Path(tmp), caller=args.caller, machine=args.machine)

    result["layerfs_commit"] = args.layerfs_commit
    result["date"] = args.date
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
