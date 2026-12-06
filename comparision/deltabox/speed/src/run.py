#!/usr/bin/env python3
"""Runner for `comparision/deltabox/speed`: per-call times of LayerFS and deltabox-lite.

Runs inside the `layerfs-vs-deltabox` image as the ordinary user `bench`
(see `../../image/run.sh`). One sample per case and arm; a case may be a
sequence of calls, reported per call. Cache state: every arm reads inputs its
own setup wrote moments before (warm from own setup writes, the same for
every arm); nothing pre-reads a measured input, and no cache is dropped
(the Docker VM is shared). No cold claim is made.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import sys
import time
import traceback

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT))

from comparision.deltabox._lib.arms import CallFailed, CallLog, Deltabox, LayerFS, Timed, sh  # noqa: E402
from comparision.deltabox._lib.identity import identity  # noqa: E402
from comparision.deltabox._lib.workloads import build_inputs, copy_tree  # noqa: E402

ARMS = ("shell", "deltabox-run", "deltabox-session", "layerfs-kept", "layerfs-oneshot")


class Rec:
    """Measured operations of one case-arm: calls, each a list of (op, seconds)."""

    def __init__(self) -> None:
        self.calls: list[list[tuple[str, float]]] = []
        self.single: dict[str, float] = {}

    def call(self, *ops: tuple[str, Timed]) -> None:
        self.calls.append([(op, t.seconds) for op, t in ops])

    def one(self, op: str, t: Timed) -> None:
        self.single[op] = round(t.seconds * 1000, 3)

    def summary(self) -> dict:
        out: dict = {"single_ms": self.single}
        if self.calls:
            totals = [sum(s for _, s in c) * 1000 for c in self.calls]
            out["calls"] = len(totals)
            out["per_call_ms"] = {
                "median": round(statistics.median(totals), 3),
                "min": round(min(totals), 3),
                "max": round(max(totals), 3),
                "first": round(totals[0], 3),
            }
            by_op: dict[str, list[float]] = {}
            for c in self.calls:
                for op, s in c:
                    by_op.setdefault(op, []).append(s * 1000)
            out["per_op_median_ms"] = {op: round(statistics.median(v), 3) for op, v in by_op.items()}
            out["all_calls_ms"] = [round(t, 3) for t in totals]
        return out


def _rss(home_or_sid: str, exe: str) -> int | None:
    """Peak RSS (VmHWM, KiB) of the live `exe` process tied to a home or session."""
    best = None
    for pid_dir in Path("/proc").iterdir():
        if not pid_dir.name.isdigit():
            continue
        try:
            cmd = (pid_dir / "cmdline").read_bytes()
            try:
                env = (pid_dir / "environ").read_bytes()
            except PermissionError:  # the LayerFS daemon is not dumpable
                env = b""
            if exe.encode() not in cmd.split(b"\0")[0] or home_or_sid.encode() not in cmd + env:
                continue
            for line in (pid_dir / "status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    kib = int(line.split()[1])
                    best = kib if best is None else max(best, kib)
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return best


def _hash_dir(root: Path) -> str:
    h = hashlib.sha256()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            p = Path(dirpath) / name
            h.update(str(p.relative_to(root)).encode())
            h.update(p.read_bytes() if p.is_file() and not p.is_symlink() else b"<link>")
    return h.hexdigest()


# --------------------------------------------------------------- case steps


class Case:
    """A speed case: a starting tree and how one call looks for each arm."""

    name = ""
    description = ""
    start: str | None = None
    arms = ARMS

    def __init__(self, inputs: dict[str, Path], inputs_root: Path) -> None:
        self.inputs = inputs
        self.inputs_root = inputs_root

    def start_into(self, dest: Path) -> None:
        dest.mkdir(parents=True, exist_ok=True)
        if self.start:
            copy_tree(self.inputs[self.start], dest)


class Repeat(Case):
    """N calls, each one command then an accept (P1, P2)."""

    def commands(self) -> list[str]:
        raise NotImplementedError

    def run(self, arm: str, root: Path) -> dict:
        log = CallLog()
        rec = Rec()
        extra: dict = {}
        cmds = self.commands()
        if arm == "shell":
            d = root / "dir"
            self.start_into(d)
            for c in cmds:
                rec.call(("command", sh(c, d, log)))
        elif arm == "deltabox-run":
            d = root / "proj"
            self.start_into(d)
            dbx = Deltabox(root / "state", log)
            for c in cmds:
                rec.call(("run --commit", dbx.run_once(d, c, commit=True)))
        elif arm == "deltabox-session":
            d = root / "proj"
            self.start_into(d)
            dbx = Deltabox(root / "state", log)
            sid, t = dbx.start(d)
            rec.one("session start", t)
            for c in cmds:
                rec.call(("exec", dbx.exec(sid, c, d)), ("commit", dbx.commit(sid)))
            extra["helper_peak_rss_kib"] = _rss(sid, "deltabox")
            rec.one("session stop", dbx.stop(sid))
        elif arm == "layerfs-kept":
            lfs, mnt = _layerfs_setup(self, root, log)
            rec.one("mount", lfs.mount("s/p", "w", mnt, "w"))
            for c in cmds:
                rec.call(("command", sh(c, mnt, log)), ("commit", lfs.commit("w")))
            extra["daemon_peak_rss_kib"] = _rss(str(lfs.home), "layerfs-daemon")
            rec.one("unmount", lfs.unmount("w"))
        elif arm == "layerfs-oneshot":
            lfs, mnt = _layerfs_setup(self, root, log)
            for c in cmds:
                rec.call(
                    ("mount", lfs.mount("s/p", "w", mnt, "w")),
                    ("command", sh(c, mnt, log)),
                    ("commit", lfs.commit("w")),
                    ("unmount", lfs.unmount("w")),
                )
            extra["daemon_peak_rss_kib"] = _rss(str(lfs.home), "layerfs-daemon")
        return {**rec.summary(), **extra, "over_budget": log.over_budget, "calls_log": log.entries}


def _layerfs_setup(case: Case, root: Path, log: CallLog) -> tuple[LayerFS, Path]:
    """Store, project from the case's starting tree, a fork `w` (setup: untimed)."""
    lfs = LayerFS(root / "home", log)
    start = root / "start"
    case.start_into(start)
    lfs.store_create("s")
    t = lfs.init("s/p", start)
    lfs.init_seconds = t.seconds  # type: ignore[attr-defined]
    lfs.fork("s/p", "w")
    shutil.rmtree(start)
    return lfs, root / "mnt"


class P1(Repeat):
    name = "P1"
    description = "no-op command (`true`) then accept, 20 calls, on a 1,000-file tree"
    start = "p1_tree"

    def commands(self) -> list[str]:
        return ["true"] * 20


class P2(Repeat):
    name = "P2"
    description = "one in-place 4 KiB write into a 32 MiB file then accept, 16 calls"
    start = "t4_base"

    def commands(self) -> list[str]:
        patch = self.inputs_root / "t4-patch.bin"
        return [
            f"dd if={patch} of=big.bin bs=4096 skip={k} seek={k * 512 + 37} count=1 conv=notrunc status=none"
            for k in range(16)
        ]


class KeepThenDrop(Case):
    """One change then accept, a second change then abort (P3, P4)."""

    keep = ""
    drop = ""

    def expected_after_abort(self, tree: Path) -> None:
        raise NotImplementedError

    def run(self, arm: str, root: Path) -> dict:
        log = CallLog()
        rec = Rec()
        extra: dict = {}
        if arm == "shell":
            d = root / "dir"
            self.start_into(d)
            rec.one("change+accept (command only)", sh(self.keep, d, log))
            rec.one("change (command only)", sh(self.drop, d, log))
        elif arm == "deltabox-run":
            d = root / "proj"
            self.start_into(d)
            dbx = Deltabox(root / "state", log)
            rec.one("change+accept", dbx.run_once(d, self.keep, commit=True))
            rec.one("change+abort", dbx.run_once(d, self.drop, commit=False))
            self.expected_after_abort(d)
        elif arm == "deltabox-session":
            d = root / "proj"
            self.start_into(d)
            dbx = Deltabox(root / "state", log)
            sid, t = dbx.start(d)
            rec.one("session start", t)
            rec.one("change", dbx.exec(sid, self.keep, d))
            rec.one("accept", dbx.commit(sid))
            rec.one("change (dropped)", dbx.exec(sid, self.drop, d))
            rec.one("abort", dbx.abort(sid))
            extra["helper_peak_rss_kib"] = _rss(sid, "deltabox")
            rec.one("session stop", dbx.stop(sid))
            self.expected_after_abort(d)
        elif arm in ("layerfs-kept", "layerfs-oneshot"):
            lfs, mnt = _layerfs_setup(self, root, log)
            extra["init_s"] = round(lfs.init_seconds, 3)  # type: ignore[attr-defined]
            rec.one("mount", lfs.mount("s/p", "w", mnt, "w"))
            rec.one("change", sh(self.keep, mnt, log))
            rec.one("accept", lfs.commit("w"))
            if arm == "layerfs-oneshot":
                rec.one("unmount", lfs.unmount("w"))
                rec.one("mount (2)", lfs.mount("s/p", "w", mnt, "w"))
            rec.one("change (dropped)", sh(self.drop, mnt, log))
            extra["daemon_peak_rss_kib"] = _rss(str(lfs.home), "layerfs-daemon")
            rec.one("abort (unmount --discard)", lfs.unmount("w", discard=True))
            rec.one("mount after abort", lfs.mount("s/p", "w", mnt, "w"))
            self.expected_after_abort(mnt)
            lfs.unmount("w")
        return {**rec.summary(), **extra, "over_budget": log.over_budget, "calls_log": log.entries}


class P3(KeepThenDrop):
    name = "P3"
    description = "1% of lines changed in 100 text files then accept; the next 1% then abort"
    start = "t3_v00"

    def __init__(self, inputs: dict[str, Path], inputs_root: Path) -> None:
        super().__init__(inputs, inputs_root)
        self.keep = f"cp {inputs_root}/t3/v01/* ."
        self.drop = f"cp {inputs_root}/t3/v02/* ."
        self.v01 = _hash_dir(inputs_root / "t3" / "v01")

    def expected_after_abort(self, tree: Path) -> None:
        if _hash_dir(tree) != self.v01:
            raise CallFailed("after abort the tree is not the accepted v01 state")


class P4(KeepThenDrop):
    name = "P4"
    description = "S1 node_modules (cp -a) into an empty project then accept; again into a second path then abort"
    start = None
    keep = "cp -a /opt/data/s1/node_modules ./node_modules"
    drop = "cp -a /opt/data/s1/node_modules ./node_modules_2"

    def expected_after_abort(self, tree: Path) -> None:
        if (tree / "node_modules_2").exists() or not (tree / "node_modules").is_dir():
            raise CallFailed("after abort node_modules_2 remains or node_modules is missing")


class P5(Case):
    name = "P5"
    description = "open a 100,000-file Git checkout, then `git status` twice"
    start = "p5_repo"
    arms = ("shell", "deltabox-run", "deltabox-session", "layerfs-kept")
    status = "git status --porcelain >/dev/null"

    def run(self, arm: str, root: Path) -> dict:
        log = CallLog()
        rec = Rec()
        extra: dict = {}
        if arm == "shell":
            d = root / "dir"
            self.start_into(d)
            rec.one("git status (1)", sh(self.status, d, log))
            rec.one("git status (2)", sh(self.status, d, log))
        elif arm == "deltabox-run":
            d = root / "proj"
            self.start_into(d)
            dbx = Deltabox(root / "state", log)
            rec.one("run --abort git status (1)", dbx.run_once(d, self.status, commit=False))
            rec.one("run --abort git status (2)", dbx.run_once(d, self.status, commit=False))
        elif arm == "deltabox-session":
            d = root / "proj"
            self.start_into(d)
            dbx = Deltabox(root / "state", log)
            sid, t = dbx.start(d)
            rec.one("session start", t)
            rec.one("git status (1)", dbx.exec(sid, self.status, d))
            rec.one("git status (2)", dbx.exec(sid, self.status, d))
            extra["helper_peak_rss_kib"] = _rss(sid, "deltabox")
            rec.one("session stop", dbx.stop(sid))
        elif arm == "layerfs-kept":
            lfs, mnt = _layerfs_setup(self, root, log)
            extra["init_s"] = round(lfs.init_seconds, 3)  # type: ignore[attr-defined]
            rec.one("mount", lfs.mount("s/p", "w", mnt, "w"))
            rec.one("git status (1)", sh(self.status, mnt, log))
            rec.one("git status (2)", sh(self.status, mnt, log))
            extra["daemon_peak_rss_kib"] = _rss(str(lfs.home), "layerfs-daemon")
            rec.one("unmount --discard", lfs.unmount("w", discard=True))
        return {**rec.summary(), **extra, "over_budget": log.over_budget, "calls_log": log.entries}


CASES = (P1, P2, P3, P4, P5)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work", type=Path, default=Path("/work"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cases", default="", help="comma-separated case names; all when empty")
    args = ap.parse_args(argv)

    selected = {c for c in args.cases.split(",") if c}
    args.out.mkdir(parents=True, exist_ok=True)
    inputs_root = args.work / "inputs"
    t0 = time.monotonic()
    inputs = build_inputs(inputs_root, speed=True)
    result = {"suite": "deltabox-speed", "identity": identity(args.work), "inputs_s": round(time.monotonic() - t0, 1)}
    print(f"[speed] inputs built in {result['inputs_s']} s", flush=True)
    rows = []
    for cls in CASES:
        if selected and cls.name not in selected:
            continue
        case = cls(inputs, inputs_root)
        row = {"case": case.name, "description": case.description, "arms": {}}
        for arm in case.arms:
            root = args.work / "rows" / f"{case.name}-{arm}"
            print(f"[speed] {case.name} {arm} ...", flush=True)
            load = Path("/proc/loadavg").read_text().split()[0]
            try:
                res = {"ok": True, **case.run(arm, root)}
            except Exception as exc:  # the row fails and is kept
                res = {"ok": False, "reason": str(exc), "trace": traceback.format_exc()[-2000:]}
            res["loadavg_1m_before"] = load
            row["arms"][arm] = res
            shown = res.get("per_call_ms", res.get("single_ms")) if res["ok"] else f"FAILED: {res['reason'][:200]}"
            print(f"[speed] {case.name} {arm}: {shown}", flush=True)
            shutil.rmtree(root, ignore_errors=True)
        rows.append(row)
        (args.out / "speed.json").write_text(json.dumps({**result, "rows": rows}, indent=1))
    result["rows"] = rows
    result["loadavg_end"] = Path("/proc/loadavg").read_text().strip()
    (args.out / "speed.json").write_text(json.dumps(result, indent=1))
    n = sum(len(r["arms"]) for r in rows)
    failed = sum(1 for r in rows for a in r["arms"].values() if not a["ok"])
    print(f"[speed] done: {n - failed} of {n} rows ran; {failed} failed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
