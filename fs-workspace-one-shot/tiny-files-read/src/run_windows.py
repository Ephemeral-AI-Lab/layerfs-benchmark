"""Nine #219 read rows on Windows NFS, local NTFS, or WSL2 ext4.

Run with Python -IB. This deliberately has no commit, TCP export or fallback.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[2]
sys.path[:0] = [str(SRC), str(ROOT)]
from cases import build_cases
from native_host import (
    BENCHMARK,
    Blocked,
    Failure,
    Host,
    host_stats,
    private,
    require_arm,
    safe_dir,
    sha,
    timeout_left,
    write,
)

from shared.src.generators import generate_tiny_files_tree

NFS = "windows-nfs"
ARMS = ("ntfs", "wsl2-ext4", NFS)
PHASES = ("Mount", "Exec", "Commit", "Unmount")
CLOCK = time.perf_counter_ns


def row_id(case):
    return case.case + "-" + case.size_label


def fresh(case):
    return {
        "id": row_id(case),
        "files": case.file_count,
        "command": case.command,
        "budget_s": case.budget_s,
        "prep_budget_s": case.prep_budget_s,
        "status": "NOT_RUN",
        "cache": "INELIGIBLE",
        "reason": "",
        "cleanup": "NOT_RUN",
        "phase_ms": dict.fromkeys(PHASES),
        "commit": "NOT_RUN",
        "rss": None,
        "observed_ns": {},
        "stage": "preflight",
        "calls": [],
    }


def reject(row, stage, error):
    row["status"] = "TIMEOUT" if isinstance(error, TimeoutError) else "FAIL"
    row["reason"] = (
        f"{stage}: {error}"
        if isinstance(error, (Failure, TimeoutError, Blocked))
        else f"{stage}: {type(error).__name__} {getattr(error, 'errno', '')}"
    )
    row["phase_ms"] = dict.fromkeys(PHASES)


def generate(folder, count):
    safe_dir(folder.parent)
    if folder.exists() or count not in {c.file_count for c in build_cases()}:
        raise Failure("expected a fresh case input")
    generate_tiny_files_tree(folder, count)


def release_input(path, n):
    # Only this row's known generator outputs. No runtime directory is an input.
    if path.name != "input" or not re.fullmatch(r"T[123]-(1|10|100)k", path.parent.name):
        raise Failure("unexpected input location")
    safe_dir(path)
    for i in range((n + 99) // 100):
        sub = path / f"d{i}"
        safe_dir(sub)
        for j in range(min(100, n - i * 100)):
            (sub / f"f{j}").unlink()
        sub.rmdir()
    path.rmdir()
    if path.exists():
        raise Failure("fixture still present")


def elapsed(row, key, start):
    value = CLOCK() - start
    row["observed_ns"][key] = value
    return value


def walk_result(data, case):
    lines = data.decode("ascii").splitlines()
    expected = 1 + case.file_count + (case.file_count + 99) // 100
    if len(lines) != 2 or not re.fullmatch(r"\d+\s+\.", lines[0]) or lines[1].strip() != str(expected):
        raise Failure(f"unexpected du / find output, expected {expected} paths")
    return {"du_blocks": int(lines[0].split()[0]), "paths": expected}


def run_one(host, base, case, row):
    work = base / row["id"]
    work.mkdir(mode=0o700)
    safe_dir(work)
    source = work / "input"
    env = host.environment(work)
    mounted = host.arm == NFS
    session = None
    ready = False
    start = None
    row["cleanup"] = "INCOMPLETE"
    row["stage"] = "input"
    try:
        setup = CLOCK()
        p = host.run(
            [
                sys.executable,
                "-IB",
                str(SRC / "run_windows.py"),
                "--generate",
                str(source),
                str(case.file_count),
            ],
            work,
            env,
            setup + int(case.prep_budget_s * 1e9),
        )
        row["generator_exit"] = p.returncode
        if p.returncode:
            raise Failure(f"generator exit {p.returncode}")
        ready = True
        safe_dir(source)
        elapsed(row, "input", setup)
        target = source
        if mounted:
            from native_nfs import Session

            session = Session(host, work, env, row)
            setup = CLOCK()
            session.prepare(source, setup + int(case.prep_budget_s * 1e9))
            elapsed(row, "prepare", setup)
        start = CLOCK()
        deadline = start + int(case.budget_s * 1e9)
        if mounted:
            target = session.mount(deadline)
        row["stage"] = "Exec"
        begin = CLOCK()
        result = host.execute(case.command, target, env, deadline)
        elapsed(row, "Exec", begin)
        row["exec_exit"] = result.returncode
        if result.returncode or result.stderr:
            if not mounted:
                row["stderr_excerpt"] = result.stderr.decode("utf-8", errors="replace")[-512:]
            raise Failure(f"bash exit {result.returncode}, stderr {len(result.stderr)} bytes")
        if case.case == "T3":
            row["walk"] = walk_result(result.stdout, case)
        elif result.stdout:
            raise Failure("unexpected stdout")
        if mounted:
            session.finish(deadline)
        elapsed(row, "command", start)
        timeout_left(deadline)
        row["status"] = "PASS"
        for phase in PHASES:
            if phase in row["observed_ns"]:
                row["phase_ms"][phase] = round(row["observed_ns"][phase] / 1e6, 3)
    except (
        Blocked,
        Failure,
        TimeoutError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as exc:
        if start is not None:
            elapsed(row, "failed_command", start)
        else:
            elapsed(row, "failed_setup", setup)
        reject(row, row["stage"], exc)
    finally:
        # Recovery never changes the measured answer or replays a CLI call.
        cleanup_start = CLOCK()
        errors = []
        if session is not None:
            try:
                session.release()
            except (
                Blocked,
                Failure,
                OSError,
                ValueError,
                KeyError,
                TypeError,
                subprocess.SubprocessError,
            ) as exc:
                errors.append(
                    "runtime " + str(exc) if isinstance(exc, Failure) else "runtime " + type(exc).__name__
                )
        if ready:
            try:
                release_input(source, case.file_count)
            except (OSError, Blocked, Failure) as exc:
                errors.append("input " + type(exc).__name__)
        elif source.exists():
            errors.append("partial input preserved")
        elapsed(row, "input_release_and_safety", cleanup_start)
        row["cleanup"] = "INCOMPLETE" if errors else "COMPLETE"
        row["cleanup_errors"] = errors
        if errors and row["status"] == "PASS":
            reject(row, "cleanup", Failure(", ".join(errors)))
    return row


def plan():
    return [fresh(case) for case in build_cases()]


def launch(arm, output, kit):
    start = CLOCK()
    private(output)
    manifest = {
        "arm": arm,
        "benchmark": BENCHMARK,
        "workers": 1,
        "seed": 1,
        "profile": "Disposable/WAL/OFF" if arm == NFS else "N/A",
        "n": 1,
        "verified_cold": False,
        "execution": "native Bash, exact #219 commands, pipefail, read-only",
        "setup": "one private generated input per row, no pre-walk",
        "budget_scope": "mount through Store release on NFS, Bash on direct controls, input lifecycle separate",
        "storage": "no Store on controls, no independent database traversal",
        "oracle": "T3 natural path count only, no extra traversal",
        "driver": str(Path(sys.executable).resolve()),
        "driver_sha256": sha(Path(sys.executable).resolve()),
        "start": host_stats(output),
        "cache": "INELIGIBLE",
        "rows": plan(),
        "argv": sys.argv,
        "source": {
            str(p.relative_to(ROOT)): sha(p)
            for p in [
                SRC / "cases.py",
                SRC / "run_windows.py",
                SRC / "native_host.py",
                SRC / "native_nfs.py",
                ROOT / "shared/src/generators.py",
            ]
        },
    }
    write(output / "plan.json", manifest)
    stop = None
    try:
        require_arm(arm, output)
        host = Host(arm, kit)
        manifest["host"] = host.info
        if arm == NFS:
            from native_nfs import prerequisites

            prerequisites(host)
    except (Blocked, Failure, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        stop = (
            str(exc)
            if isinstance(exc, (Blocked, Failure))
            else f"preflight {type(exc).__name__}: {getattr(exc, 'errno', '')}"
        )
    for case, row in zip(build_cases(), manifest["rows"], strict=True):
        if stop is not None:
            row["reason"] = stop
        else:
            run_one(host, output, case, row)
            if row["cleanup"] != "COMPLETE":
                stop = "previous cleanup incomplete, remaining rows withheld"
        write(output / (row["id"] + ".json"), row)
        print(row["id"], row["status"], row["reason"], row["cleanup"], flush=True)
    manifest["end"] = host_stats(output)
    manifest["wall_s"] = round((CLOCK() - start) / 1e9, 3)
    statuses = {row["status"] for row in manifest["rows"]}
    clean = {row["cleanup"] for row in manifest["rows"]}
    manifest["cleanup"] = (
        "INCOMPLETE" if "INCOMPLETE" in clean else "COMPLETE" if "COMPLETE" in clean else "NOT_RUN"
    )
    write(output / "results.json", manifest)
    if statuses == {"NOT_RUN"}:
        return 77
    return 0 if statuses == {"PASS"} and clean == {"COMPLETE"} else 1


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise SystemExit("use python -IB for an isolated runner")
    if len(sys.argv) == 4 and sys.argv[1] == "--generate":
        folder = Path(sys.argv[2])
        if folder.parent != Path.cwd() or folder.name != "input":
            raise SystemExit("unexpected generator root")
        generate(folder, int(sys.argv[3]))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new, absolute output directory")
    parser.add_argument("--kit", type=Path, help="matching release binaries and Windows job tools")
    args = parser.parse_args()
    if not args.out.is_absolute() or args.out.exists():
        parser.error("--out must be a new absolute path")
    return launch(args.arm, args.out, args.kit)


if __name__ == "__main__":
    raise SystemExit(main())
