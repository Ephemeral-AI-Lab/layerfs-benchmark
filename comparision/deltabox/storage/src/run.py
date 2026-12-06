#!/usr/bin/env python3
"""Runner for `comparision/deltabox/storage`: bytes kept by LayerFS, deltabox-lite and Git.

Runs inside the `layerfs-vs-deltabox` image as the ordinary user `bench`
(see `../../image/run.sh`). Nothing is timed; wall time per row is a
diagnostic. Each row has its own folders under `<work>/rows/`, removed after
the row is measured.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import StorageCase, build_cases  # noqa: E402

from comparision.deltabox._lib.arms import CallFailed, CallLog, Deltabox, Git, LayerFS, sh, tree_bytes  # noqa: E402
from comparision.deltabox._lib.identity import identity  # noqa: E402
from comparision.deltabox._lib.workloads import build_inputs, copy_tree  # noqa: E402


def _start_folder(case: StorageCase, inputs: dict[str, Path], dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    if case.start:
        copy_tree(inputs[case.start], dest)


def _cmd(step: str, inputs_root: Path) -> str:
    return step.replace("{in}", str(inputs_root))


def _wait_daemon_exit(home: Path, cap_s: float = 90.0) -> float:
    """Readiness wait (not a retry): host-mode daemons end 60 s after their last unmount."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < cap_s:
        alive = False
        for pid_dir in Path("/proc").iterdir():
            if not pid_dir.name.isdigit():
                continue
            try:
                cmd = (pid_dir / "cmdline").read_bytes()
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            # The daemon is not dumpable (its environ is unreadable); its
            # command line names its setup file under the home.
            if b"layerfs-daemon" in cmd.split(b"\0")[0] and str(home).encode() in cmd:
                alive = True
                break
        if not alive:
            return time.monotonic() - t0
        time.sleep(1.0)
    raise CallFailed(f"host daemon of {home} still running after {cap_s:.0f} s")


def layerfs_floor(work: Path) -> dict:
    """Empty-Store floor: store create + one project from an empty folder, quiesced."""
    log = CallLog()
    root = work / "rows" / "floor"
    lfs = LayerFS(root / "home", log)
    lfs.store_create("s")
    (root / "empty").mkdir(parents=True)
    lfs.init("s/p0", root / "empty")
    db, wal = lfs.store_bytes("s")
    stats = lfs.answer("store", "get", "s", "--with", "stats")["stats"]
    shutil.rmtree(root)
    return {"db": db, "wal": wal, "stats": stats, "calls": log.entries}


def run_layerfs(case: StorageCase, inputs: dict[str, Path], inputs_root: Path, work: Path) -> dict:
    log = CallLog()
    root = work / "rows" / f"{case.case}-layerfs"
    lfs = LayerFS(root / "home", log)
    t0 = time.monotonic()
    try:
        lfs.store_create("s")
        for j in range(case.projects):
            start = root / f"start{j}"
            _start_folder(case, inputs, start)
            project = f"s/p{j}"
            lfs.init(project, start)
            lfs.fork(project, "w")
            mnt = root / f"mnt{j}"
            lfs.mount(project, "w", mnt, f"w{j}")
            for n, step in enumerate(case.steps, start=1):
                sh(_cmd(step, inputs_root), mnt, log)
                lfs.commit(f"w{j}", f"step {n}")
            lfs.unmount(f"w{j}")
        waited = _wait_daemon_exit(lfs.home)
        db, wal = lfs.store_bytes("s")
        stats = lfs.answer("store", "get", "s", "--with", "stats")["stats"]
        return {
            "ok": True,
            "db": db,
            "wal": wal,
            "stats": stats,
            "daemon_exit_wait_s": round(waited, 1),
            "wall_s": round(time.monotonic() - t0, 1),
            "over_budget": log.over_budget,
            "calls": log.entries,
        }
    except Exception as exc:  # the row fails and is kept
        return {"ok": False, "reason": str(exc), "trace": traceback.format_exc()[-2000:], "calls": log.entries}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def run_deltabox(case: StorageCase, inputs: dict[str, Path], inputs_root: Path, work: Path) -> dict:
    log = CallLog()
    root = work / "rows" / f"{case.case}-deltabox"
    dbx = Deltabox(root / "state", log)
    t0 = time.monotonic()
    peak = {"apparent": 0, "allocated": 0}
    try:
        sids = []
        for j in range(case.projects):
            proj = root / f"p{j}"
            _start_folder(case, inputs, proj)
            sid, _ = dbx.start(proj)
            sids.append(sid)
            for step in case.steps:
                dbx.exec(sid, _cmd(step, inputs_root), proj)
                pending = dbx.state_bytes()  # pending undo before the accept
                peak["apparent"] = max(peak["apparent"], pending.apparent)
                peak["allocated"] = max(peak["allocated"], pending.allocated)
                dbx.commit(sid)
            dbx.stop(sid)
        state = dbx.state_bytes()
        live = [tree_bytes(root / f"p{j}") for j in range(case.projects)]
        return {
            "ok": True,
            "peak_state": peak,
            "state_after_stop": state.__dict__,
            "live_tree": {
                "apparent": sum(b.apparent for b in live),
                "allocated": sum(b.allocated for b in live),
                "files": sum(b.files for b in live),
            },
            "sessions": sids,
            "wall_s": round(time.monotonic() - t0, 1),
            "over_budget": log.over_budget,
            "calls": log.entries,
        }
    except Exception as exc:
        return {"ok": False, "reason": str(exc), "trace": traceback.format_exc()[-2000:], "calls": log.entries}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _hash_tree(root: Path, seen: dict[str, int]) -> int:
    """Add each file's content hash to `seen`; return the state's logical bytes."""
    total = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in filenames:
            p = Path(dirpath) / name
            if p.is_symlink() or not p.is_file():
                continue
            data = p.read_bytes()
            total += len(data)
            seen.setdefault(hashlib.sha256(data).hexdigest(), len(data))
    return total


def run_git(case: StorageCase, inputs: dict[str, Path], inputs_root: Path, work: Path) -> dict:
    """History for deltabox-lite: one Git commit per accepted state, then one full repack.

    Also measures the logical bytes of every state and the whole-file unique
    bytes (distinct file contents across all states).
    """
    log = CallLog()
    root = work / "rows" / f"{case.case}-git"
    t0 = time.monotonic()
    logical = 0
    states = 0
    seen: dict[str, int] = {}
    try:
        packs = git_dirs = 0
        live_apparent = 0
        for j in range(case.projects):
            repo = root / f"p{j}"
            _start_folder(case, inputs, repo)
            git = Git(repo, log)
            git.init()
            logical += _hash_tree(repo, seen)
            states += 1
            git.accept("start")
            for n, step in enumerate(case.steps, start=1):
                sh(_cmd(step, inputs_root), repo, log)
                logical += _hash_tree(repo, seen)
                states += 1
                git.accept(f"step {n}")
            pack, git_total = git.repack_bytes()
            packs += pack
            git_dirs += git_total
            live_apparent += tree_bytes(repo, exclude=(".git",)).apparent
        return {
            "ok": True,
            "pack_idx": packs,
            "git_dir": git_dirs,
            "live_tree_apparent": live_apparent,
            "logical": logical,
            "states": states,
            "whole_file_unique": sum(seen.values()),
            "wall_s": round(time.monotonic() - t0, 1),
            "over_budget": log.over_budget,
            "calls": log.entries,
        }
    except Exception as exc:
        return {"ok": False, "reason": str(exc), "trace": traceback.format_exc()[-2000:], "calls": log.entries}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", type=Path, default=Path("/work"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cases", default="", help="comma-separated case names; all when empty")
    args = ap.parse_args(argv)

    selected = {c for c in args.cases.split(",") if c}
    cases = [c for c in build_cases() if not selected or c.case in selected]
    args.out.mkdir(parents=True, exist_ok=True)
    inputs_root = args.work / "inputs"
    t0 = time.monotonic()
    inputs = build_inputs(inputs_root, speed=False)
    result = {"suite": "deltabox-storage", "identity": identity(args.work), "inputs_s": round(time.monotonic() - t0, 1)}
    print(f"[storage] inputs built in {result['inputs_s']} s", flush=True)
    result["floor"] = layerfs_floor(args.work)
    rows = []
    for case in cases:
        row = {"case": case.case, "description": case.description, "isolates": case.isolates, "origin": case.origin}
        for arm, fn in (("git", run_git), ("layerfs", run_layerfs), ("deltabox", run_deltabox)):
            print(f"[storage] {case.case} {arm} ...", flush=True)
            row[arm] = fn(case, inputs, inputs_root, args.work)
            status = "ok" if row[arm]["ok"] else f"FAILED: {row[arm]['reason'][:200]}"
            print(f"[storage] {case.case} {arm}: {status}", flush=True)
        rows.append(row)
        (args.out / "storage.json").write_text(json.dumps({**result, "rows": rows}, indent=1))
    result["rows"] = rows
    (args.out / "storage.json").write_text(json.dumps(result, indent=1))
    failed = sum(1 for r in rows for a in ("git", "layerfs", "deltabox") if not r[a]["ok"])
    print(f"[storage] done: {len(rows) * 3 - failed} of {len(rows) * 3} rows ran; {failed} failed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
