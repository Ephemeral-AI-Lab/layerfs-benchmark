"""The three tools under comparison, driven the same way: one attempt per call.

- LayerFS: the public `layerfs` CLI on the built-in `linux-host` machine, a
  SQLite Store under the row's private `LAYERFS_ROOT`, host-mode Workspaces
  (`workspace mount --host`). Commands run as plain processes in the mount.
- deltabox-lite: the `deltabox` CLI, `cbcow-through` (its default Linux fast
  path, required with `--require-fs-mode`), state under the row's
  `DELTABOX_STATE_DIR`, outside the project. Commands run in its sandbox.
- Git: plain `git` on an ordinary folder; history only.

No call is retried. A failed call raises `CallFailed` with its output, and the
row is recorded as failed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import subprocess
import time

DAEMON = "/opt/layerfs/bin/layerfs-daemon"
CALL_CAP_S = 120  # repository rule: no command runs longer than 2 minutes
BUDGET_S = 15  # measurement workflow: a performance command within 15 s


class CallFailed(RuntimeError):
    pass


@dataclass
class Timed:
    seconds: float
    stdout: str


@dataclass
class CallLog:
    """Every call a row made, in order, kept in the local evidence."""

    entries: list[dict] = field(default_factory=list)
    over_budget: list[str] = field(default_factory=list)

    def add(self, argv: list[str], cwd: str | None, seconds: float, rc: int, out: str, err: str) -> None:
        self.entries.append(
            {"argv": argv, "cwd": cwd, "seconds": round(seconds, 6), "rc": rc, "stdout": out[-2000:], "stderr": err[-2000:]}
        )
        if seconds > BUDGET_S:
            self.over_budget.append(f"{' '.join(argv)[:120]} took {seconds:.1f} s")


def run(argv: list[str], log: CallLog, *, cwd: Path | str | None = None, env: dict | None = None) -> Timed:
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            argv,
            cwd=str(cwd) if cwd else None,
            env=env,
            capture_output=True,
            text=True,
            timeout=CALL_CAP_S,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired as exc:
        log.add(argv, str(cwd) if cwd else None, CALL_CAP_S, -1, "", "timeout")
        raise CallFailed(f"{argv[:4]} reached the {CALL_CAP_S} s cap") from exc
    dt = time.perf_counter() - t0
    log.add(argv, str(cwd) if cwd else None, dt, proc.returncode, proc.stdout, proc.stderr)
    if proc.returncode != 0:
        raise CallFailed(f"{argv[:4]} exit {proc.returncode}: {proc.stderr.strip()[-600:] or proc.stdout.strip()[-600:]}")
    return Timed(dt, proc.stdout)


def sh(command: str, cwd: Path, log: CallLog, env: dict | None = None) -> Timed:
    return run(["sh", "-c", command], log, cwd=cwd, env=env)


# --------------------------------------------------------------------- bytes


@dataclass(frozen=True)
class Bytes:
    apparent: int  # sum of st_size of regular files (hard links once)
    allocated: int  # sum of st_blocks * 512 (hard links once)
    files: int


def tree_bytes(root: Path, *, exclude: tuple[str, ...] = ()) -> Bytes:
    seen: set[tuple[int, int]] = set()
    apparent = allocated = files = 0
    if not root.exists():
        return Bytes(0, 0, 0)
    for dirpath, dirnames, filenames in os.walk(root):
        if exclude:
            dirnames[:] = [d for d in dirnames if d not in exclude]
        for name in filenames:
            st = os.lstat(os.path.join(dirpath, name))
            key = (st.st_dev, st.st_ino)
            if key in seen:
                continue
            seen.add(key)
            files += 1
            if os.path.isfile(os.path.join(dirpath, name)) and not os.path.islink(os.path.join(dirpath, name)):
                apparent += st.st_size
            allocated += st.st_blocks * 512
    return Bytes(apparent, allocated, files)


# ------------------------------------------------------------------- LayerFS


class LayerFS:
    """One private LayerFS home (its own `LAYERFS_ROOT`) with SQLite Stores on linux-host."""

    def __init__(self, home: Path, log: CallLog) -> None:
        self.home = home
        self.log = log
        home.mkdir(parents=True, exist_ok=True)
        self.env = dict(os.environ, LAYERFS_ROOT=str(home))
        # A new home has no daemon recorded for linux-host; record the one
        # built with this CLI (the fix LayerFS names when it is missing).
        self.call("machine", "update", "linux-host", "--daemon", DAEMON)

    def call(self, *args: str) -> Timed:
        return run(["layerfs", *args, "--json"], self.log, env=self.env)

    def answer(self, *args: str) -> dict:
        return json.loads(self.call(*args).stdout or "{}")

    def store_create(self, store: str) -> None:
        self.call("store", "create", store)

    def init(self, project: str, folder: Path) -> Timed:
        return self.call("project", "init", project, str(folder))

    def fork(self, project: str, branch: str) -> None:
        self.call("branch", "fork", project, branch, "main")

    def mount(self, project: str, branch: str, path: Path, name: str) -> Timed:
        path.mkdir(parents=True, exist_ok=True)
        return self.call("workspace", "mount", project, branch, "--host", "--path", str(path), "--name", name)

    def commit(self, name: str, msg: str = "step") -> Timed:
        return self.call("workspace", "commit", f"host:{name}", "-m", msg)

    def unmount(self, name: str, *, discard: bool = False) -> Timed:
        args = ["workspace", "unmount", f"host:{name}"]
        if discard:
            args.append("--discard")
        return self.call(*args)

    def store_files(self, store: str) -> list[Path]:
        """The Store's SQLite files (database and WAL) in this home."""
        out = []
        for p in self.home.rglob("*"):
            if p.is_file() and store in p.parts and (p.suffix in (".sqlite", ".db") or p.name.endswith(("-wal", ".sqlite-wal"))):
                out.append(p)
        return out

    def store_bytes(self, store: str) -> tuple[int, int]:
        """(database st_size, WAL st_size) of a quiesced Store."""
        db = wal = 0
        for p in self.store_files(store):
            if p.name.endswith("-wal"):
                wal += p.stat().st_size
            else:
                db += p.stat().st_size
        if db == 0:
            raise CallFailed(f"no SQLite file found for Store {store} under {self.home}")
        return db, wal


# -------------------------------------------------------------- deltabox-lite


class Deltabox:
    """deltabox-lite with its state kept outside the project."""

    FS_MODE = "cbcow-through"

    def __init__(self, state: Path, log: CallLog) -> None:
        self.state = state
        self.log = log
        state.mkdir(parents=True, exist_ok=True)
        self.env = dict(os.environ, DELTABOX_STATE_DIR=str(state))
        self.projects: dict[str, Path] = {}  # session calls run in their project (`--project .`)

    def call(self, args: list[str], cwd: Path | None = None) -> Timed:
        return run(["deltabox", *args], self.log, cwd=cwd, env=self.env)

    def start(self, project: Path) -> tuple[str, Timed]:
        t = self.call(
            ["session", "start", str(project), "--fs-mode", self.FS_MODE, "--require-fs-mode", "--policy", str(self.POLICY)],
            cwd=project,
        )
        sid = t.stdout.strip().splitlines()[-1].strip()
        if not sid:
            raise CallFailed("session start printed no session id")
        self.projects[sid] = project
        return sid, t

    # Inputs live outside the project; the policy grants reading them.
    POLICY = Path(__file__).resolve().parent / "deltabox-policy.toml"

    def exec(self, sid: str, command: str, cwd: Path) -> Timed:
        t = self.call(["exec", sid, "--", "sh", "-c", command], cwd=cwd)
        answer = json.loads(t.stdout)
        if answer.get("exit_code") != 0:
            raise CallFailed(f"sandboxed command exit {answer.get('exit_code')}: {answer.get('stderr', '')[-600:]}")
        return t

    def commit(self, sid: str) -> Timed:
        return self.call(["commit", sid], cwd=self.projects[sid])

    def abort(self, sid: str) -> Timed:
        return self.call(["abort", sid], cwd=self.projects[sid])

    def stop(self, sid: str) -> Timed:
        return self.call(["session", "stop", sid], cwd=self.projects[sid])

    def run_once(self, project: Path, command: str, *, commit: bool) -> Timed:
        return self.call(
            ["run", "--commit" if commit else "--abort", "--fs-mode", self.FS_MODE, "--require-fs-mode", "--policy", str(self.POLICY), "--", "sh", "-c", command],
            cwd=project,
        )

    def state_bytes(self) -> Bytes:
        return tree_bytes(self.state)


# ----------------------------------------------------------------------- Git


class Git:
    def __init__(self, repo: Path, log: CallLog) -> None:
        self.repo = repo
        self.log = log
        self.env = dict(
            os.environ,
            GIT_AUTHOR_DATE="2026-12-07T00:00:00Z",
            GIT_COMMITTER_DATE="2026-12-07T00:00:00Z",
        )

    def git(self, *args: str) -> Timed:
        return run(["git", "-c", "gc.auto=0", *args], self.log, cwd=self.repo, env=self.env)

    def init(self) -> None:
        self.git("init", "-q", "-b", "main")

    def accept(self, msg: str) -> Timed:
        self.git("add", "-A")
        return self.git("commit", "-q", "--allow-empty", "-m", msg)

    def repack_bytes(self) -> tuple[int, int]:
        """(pack + idx bytes, whole .git apparent bytes) after one full repack."""
        self.git("repack", "-a", "-d", "-f", "--window=10", "--depth=50", "-q")
        packs = self.repo / ".git" / "objects" / "pack"
        pack = sum(p.stat().st_size for p in packs.iterdir() if p.suffix in (".pack", ".idx"))
        return pack, tree_bytes(self.repo / ".git").apparent


# ----------------------------------------------------------------- peak RSS


def peak_rss_kib(name_fragment: str) -> dict[int, int]:
    """VmHWM (KiB) of live processes whose command line contains the fragment."""
    out: dict[int, int] = {}
    for pid_dir in Path("/proc").iterdir():
        if not pid_dir.name.isdigit():
            continue
        try:
            cmd = (pid_dir / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
            if name_fragment not in cmd or "python" in cmd.split(" ")[0]:
                continue
            for line in (pid_dir / "status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    out[int(pid_dir.name)] = int(line.split()[1])
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return out
