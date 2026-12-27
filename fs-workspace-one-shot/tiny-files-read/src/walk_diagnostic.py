"""A separate diagnostic for T3, with no change to the nine registered cases."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
from native_host import Host, host_stats, private, require_arm, safe_dir, sha, timeout_left, write
from ntfs_walk import FIXTURES
from run_windows import build_cases, generate_tiny_files_tree, walk_result

PROBES = ("bash-50k", "native-check", "native-50k", "native-100k")
NATIVE = SRC / "ntfs_walk.py"
TRACE = "@walk-\u0024{EPOCHREALTIME}@ "
COMMAND = "du -s . && find . | wc -l"
T3 = next(case for case in build_cases() if case.case == "T3")
if T3.command != COMMAND:
    raise RuntimeError("T3 command changed")


class PythonWorkers:
    """Kit-free mode for the two single-process Python helpers only."""

    def __init__(self):
        self.info = {"python": sys.executable, "python_sha256": sha(Path(sys.executable))}

    @staticmethod
    def environment(work):
        env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "WINDIR", "SYSTEMDRIVE")}
        env.update(HOME=str(work), TEMP=str(work), TMP=str(work), LAYERFS_CONSTRUCTION_WORKERS="1")
        return env

    @staticmethod
    def run(argv, cwd, env, deadline):
        # Neither Python helper starts descendants. Bash, CLI and daemon
        # invocations always require the release kit's Windows job supervisor.
        if argv not in (
            [sys.executable, "-IB", str(Path(__file__).resolve()), "--fixture"],
            [sys.executable, "-IB", str(NATIVE), "--fixture-walk"],
        ):
            raise ValueError("expected a single Python fixture worker")
        try:
            return subprocess.run(
                argv,
                cwd=cwd,
                env=env,
                capture_output=True,
                stdin=subprocess.DEVNULL,
                timeout=timeout_left(deadline),
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise TimeoutError("fixture worker exceeded wall budget") from None


def parse_trace(stderr):
    """Read only expected Bash event tags. Never copy arbitrary shell text into receipts."""
    marks = {}
    other = 0
    for line in stderr.splitlines():
        event = re.fullmatch(rb"@walk-(\d+)\.(\d{6})@ (du -s \.|find \.|wc -l)", line)
        if not event:
            other += 1
            continue
        command = event[3].decode("ascii").split()[0]
        if command in marks:
            raise ValueError("repeated command")
        marks[command] = int(event[1]) * 1_000_000 + int(event[2])
    return marks, other


def breakdown(stderr, stdout, complete, end_us):
    marks, other = parse_trace(stderr)
    out = {"marks_us": marks, "stderr_other_lines": other, "du_completed": False}
    stages = [marks[name] for name in ("find", "wc") if name in marks]
    # Bash starts the pipeline only following a successful du.
    prefix = stdout.splitlines()[:1]
    has_size = bool(prefix and re.fullmatch(rb"\d+\s+\.", prefix[0]))
    out["du_completed"] = bool(stages) or (complete and has_size)
    if "du" in marks and stages and marks["du"] <= min(stages) <= end_us:
        out["du_until_pipeline_us"] = min(stages) - marks["du"]
        if complete:
            out["pipeline_to_exit_us"] = end_us - min(stages)
    if not complete:
        out["last_observation"] = (
            "find | wc"
            if stages
            else "du returned size"
            if has_size
            else "du"
            if "du" in marks
            else "before trace"
        )
    return out


def trace_once(host, source, env, case):
    args = [str(host.bin), "--noprofile", "--norc", "-o", "pipefail", "-x", "-c", case.command]
    start = time.perf_counter_ns()
    try:
        result = host.capture(
            args, cwd=source, env={**env, "PS4": TRACE}, timeout=case.budget_s, stdin=subprocess.DEVNULL
        )
        code, stdout, stderr = result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired as exc:
        code, stdout, stderr = None, exc.stdout or b"", exc.stderr or b""
    elapsed = time.perf_counter_ns() - start
    end = time.time_ns() // 1000
    state = "TIMEOUT" if code is None or elapsed > case.budget_s * 1e9 else "FAIL" if code else "PASS"
    detail = breakdown(stderr, stdout, state == "PASS", end)
    if state == "PASS" and (detail["stderr_other_lines"] or set(detail["marks_us"]) != {"du", "find", "wc"}):
        state = "FAIL"
    row = {"status": state, "wall_ns_including_drain": elapsed, "exit": code, "trace": detail}
    if state == "PASS":
        row["walk"] = walk_result(stdout, case)
    return row


def native_once(host, source, env, case):
    start = time.perf_counter_ns()
    try:
        result = host.run(
            [sys.executable, "-IB", str(NATIVE), "--fixture-walk"],
            source,
            env,
            start + int(1e9 * case.budget_s),
        )
    except TimeoutError:
        return {"status": "TIMEOUT", "wall_ns_including_drain": time.perf_counter_ns() - start, "exit": None}
    elapsed = time.perf_counter_ns() - start
    row = {"wall_ns_including_drain": elapsed, "exit": result.returncode, "status": "FAIL"}
    if elapsed > case.budget_s * 1e9:
        row["status"] = "TIMEOUT"
    elif not result.returncode and not result.stderr:
        data = json.loads(result.stdout)
        total = case.file_count
        if (
            data["files"] == total
            and data["paths"] == total + total // 100 + 1
            and data["logical_bytes"] == sum((i * 37) % 4097 for i in range(total))
        ):
            row.update(status="PASS", walk=data)
    return row


def release_fixture(folder, count):
    if folder.name != "input" or FIXTURES.get(folder.parent.name) != count:
        raise ValueError("unexpected diagnostic input")
    safe_dir(folder)
    for i in range(count // 100):
        directory = folder / f"d{i}"
        safe_dir(directory)
        for j in range(100):
            (directory / f"f{j}").unlink()
        directory.rmdir()
    folder.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--kit", type=Path, help="release kit, required for Bash only")
    parser.add_argument("--probe", choices=PROBES, default="bash-50k")
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.platform != "win32":
        parser.error("run with native Windows python -IB")
    native = args.probe.startswith("native-")
    if not native and args.kit is None:
        parser.error("Bash diagnostics require --kit to control the whole process tree")
    folder = args.out
    safe_dir(folder.parent)
    require_arm("ntfs", folder.parent)
    host = PythonWorkers() if args.kit is None else Host("ntfs", args.kit)
    private(folder)
    size = args.probe.split("-")[1]
    count = FIXTURES[f"T3-{size}"]
    case = replace(
        T3,
        size_label=size,
        file_count=count,
        budget_s={"check": 8, "50k": 15, "100k": 25}[size],
        prep_budget_s=8 if size == "check" else 300,
    )
    info = {
        "id": f"diagnostic-T3-{args.probe}",
        "command": "python -IB ntfs_walk.py --fixture-walk" if native else case.command,
        "arm": "ntfs",
        "host": host.info,
        "timing": "INELIGIBLE",
        "cache": "as prepared, uncontrolled",
        "count": count,
        "on_clock": "one native Python process including startup and checks"
        if native
        else "Bash with xtrace, one invocation including both stages",
        "limit_s": case.budget_s,
        "prep_limit_s": case.prep_budget_s,
        "n": 1,
        "seed": 1,
        "workers": 1,
        "runner_sha256": sha(Path(__file__)),
        "worker_sha256": sha(NATIVE) if native else None,
        "generator_sha256": sha(SRC.parents[2] / "shared/src/generators.py"),
        "start": host_stats(folder),
        "commit": "NOT_RUN",
    }
    write(folder / "plan.json", info)
    work = folder / f"T3-{case.size_label}"
    work.mkdir()
    safe_dir(work)
    source = work / "input"
    result = {"status": "NOT_RUN", "cleanup": "INCOMPLETE"}
    ready = False
    try:
        start = time.perf_counter_ns()
        # Generator and cleanup are separate from the timed workload.
        generation = host.run(
            [sys.executable, "-IB", str(Path(__file__).resolve()), "--fixture"],
            work,
            host.environment(work),
            start + int(1e9 * case.prep_budget_s),
        )
        result["generation_ns"] = time.perf_counter_ns() - start
        if generation.returncode or result["generation_ns"] > case.prep_budget_s * 1e9:
            raise RuntimeError("input generation failed or exceeded the setup limit")
        ready = True
        probe = native_once if native else trace_once
        result.update(probe(host, source, host.environment(work), case))
        print(result["status"], result.get("trace", result.get("walk")), flush=True)
    except Exception as exc:
        result.update(status="TIMEOUT" if isinstance(exc, TimeoutError) else "FAIL", error=type(exc).__name__)
        raise
    finally:
        try:
            if ready:
                start = time.perf_counter_ns()
                release_fixture(source, count)
                result["release_ns"] = time.perf_counter_ns() - start
                result["cleanup"] = "COMPLETE"
        finally:
            write(folder / "result.json", dict(info, **result, end=host_stats(folder)))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--fixture"]:
        where = Path.cwd()
        safe_dir(where)
        if where.name not in FIXTURES or any(where.iterdir()):
            raise SystemExit("need a fresh diagnostic input")
        generate_tiny_files_tree(where / "input", FIXTURES[where.name])
    else:
        raise SystemExit(main())
