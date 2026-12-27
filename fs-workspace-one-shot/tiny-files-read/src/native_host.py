"""Bounded native processes and evidence for read-only host workloads."""

from __future__ import annotations

import ctypes as ct
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = sys.platform == "win32"
BUILD = "222798f58543893b46746e76a04a8b9ad7225010"
BENCHMARK = "7f801df209f78f5c0ebfacd8978807e7a7a3492e"
# The two process harness files only. No SDK or product internals.
JOB_TOOLS = {
    "windows_test.py": "10199262d0fc0a5ce61edd5c7f5875d69e4f4ae4f425c53e171b8708e235b2d1",
    "windows_test_job.py": "f479e8789c7e472a5946c5d9159e7b685ce10f7ddebd9e4ce47b713fe6fbeea5",
}
TOOLS = ("bash", "find", "xargs", "stat", "cat", "du", "wc")


class Blocked(Exception):
    """A precondition failed before borrowing resources."""


class Failure(Exception):
    """A single attempt failed. The caller retains the operation and exit code."""


def sha(path):
    with path.open("rb") as fp:
        digest = hashlib.sha256()
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            digest.update(block)
        return digest.hexdigest()


def write(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as fp:
        json.dump(value, fp, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False)
        fp.write("\n")


def safe_dir(path):
    if not path.is_absolute() or path.resolve(strict=True) != path or not path.is_dir():
        raise Blocked("expected a canonical absolute directory")
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise Blocked("redirected directory")


def private(path):
    safe_dir(path.parent)
    path.mkdir(mode=0o700)
    safe_dir(path)
    if WINDOWS:
        root = Path(os.environ["SystemRoot"]) / "System32"
        who = subprocess.check_output([root / "whoami.exe", "/user", "/fo", "csv", "/nh"], timeout=5)
        sid = re.search(rb"S-1-5-[0-9-]+", who)
        if not sid:
            raise Blocked("cannot verify owner SID")
        subprocess.run(
            [
                root / "icacls.exe",
                path,
                "/inheritance:r",
                "/grant:r",
                f"*{sid.group().decode()}:(OI)(CI)F",
                "*S-1-5-18:(OI)(CI)F",
            ],
            check=True,
            capture_output=True,
            timeout=5,
        )


def host_stats(parent):
    return {
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "disk_free_bytes": shutil.disk_usage(parent).free,
        "load_average_1min": os.getloadavg()[0] if hasattr(os, "getloadavg") else None,
        "logical_cpu": os.cpu_count(),
        "os": platform.platform(),
        "python": platform.python_version(),
    }


def filesystem(path):
    if WINDOWS:
        import ctypes.wintypes as w

        if not re.fullmatch(r"[a-zA-Z]:", path.drive):
            raise Blocked("a local NTFS volume is required")
        kernel = ct.WinDLL("kernel32", use_last_error=True)
        if kernel.GetDriveTypeW(str(path.anchor)) != 3:
            raise Blocked("expected fixed local disk")
        name = ct.create_unicode_buffer(32)
        if not kernel.GetVolumeInformationW(
            str(path.anchor), None, 0, None, None, None, name, w.DWORD(len(name))
        ):
            raise ct.WinError(ct.get_last_error())
        return name.value
    return subprocess.check_output(
        ["/usr/bin/findmnt", "-n", "-o", "FSTYPE", "-T", path], timeout=4, text=True
    ).strip()


def require_arm(arm, location):
    if arm == "wsl2-ext4":
        if WINDOWS or "microsoft-standard-wsl2" not in platform.release().lower():
            raise Blocked("run inside WSL2 on a private ext4 directory")
        if filesystem(location) != "ext4":
            raise Blocked("the WSL2 control requires ext4, not a Windows drive")
    elif not WINDOWS or filesystem(location) != "NTFS":
        raise Blocked("run on native Windows in a private NTFS directory")


def timeout_left(deadline):
    left = (deadline - time.perf_counter_ns()) / 1e9
    if left <= 0:
        raise TimeoutError("budget exhausted")
    return left


def require_kit(kit):
    if kit is None:
        raise Blocked("supply --kit pointing at the matching Windows release kit")
    safe_dir(kit)
    data = json.loads((kit / "windows-build.json").read_text(encoding="utf-8"))
    if data.get("tree") != BUILD or "--release" not in data["flags"]:
        raise Blocked("CLI adapter requires the pinned Windows source tree and release grammar")
    for name in ("layerfs.exe", "layerfs-daemon.exe"):
        p = kit / "bin" / name
        if p.resolve(strict=True) != p or sha(p) != data["files"][name]:
            raise Blocked("CLI / daemon fingerprint mismatch")
    for name, digest in JOB_TOOLS.items():
        p = kit / "tools" / name
        if p.resolve(strict=True) != p or sha(p) != digest:
            raise Blocked("Windows job helper fingerprint mismatch")
    return data


def linux_capture(argv, env, cwd, timeout):
    with subprocess.Popen(
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd=cwd,
        start_new_session=True,
    ) as child:
        try:
            stdout, stderr = child.communicate(timeout=timeout)
        except BaseException:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.communicate(timeout=2)
            raise
        return subprocess.CompletedProcess(argv, child.returncode, stdout, stderr)


class Host:
    def __init__(self, arm, kit):
        self.arm = arm
        self.kit = kit
        self.info = {}
        if WINDOWS:
            self.info["build"] = require_kit(kit)
            sys.path.insert(0, str(kit / "tools"))
            import windows_test

            self.capture = windows_test.run_captured
            folder = Path(os.environ["ProgramFiles"]) / "Git/usr/bin"
            path = [folder, Path(os.environ["SystemRoot"]) / "System32", Path(os.environ["SystemRoot"])]
            suffix = ".exe"
        else:
            self.capture = linux_capture
            folder = Path("/usr/bin")
            path = [folder, Path("/bin")]
            suffix = ""
        self.bin = folder / ("bash" + suffix)
        self.info["tools"] = {}
        for tool in TOOLS:
            exe = folder / (tool + suffix)
            if not exe.is_file():
                raise Blocked(f"required command not found: {tool}")
            self.info["tools"][tool] = {"path": str(exe), "sha256": sha(exe)}
        kept = {
            "SYSTEMROOT",
            "WINDIR",
            "SYSTEMDRIVE",
            "COMSPEC",
            "USERPROFILE",
            "PROGRAMFILES",
            "PROGRAMFILES(X86)",
            "PROGRAMW6432",
            "PATHEXT",
            "LOCALAPPDATA",
            "APPDATA",
            "USERNAME",
        }
        self.env = {k: v for k, v in os.environ.items() if k.upper() in kept}
        self.env.update(
            PATH=os.pathsep.join(map(str, path)),
            LC_ALL="C",
            LANG="C",
            TZ="UTC",
            PYTHONDONTWRITEBYTECODE="1",
            LAYERFS_CONSTRUCTION_WORKERS="1",
            LAYERFS_CALLER="tiny-files-read",
            CHERE_INVOKING="1",
        )
        if WINDOWS:
            self.info["windows_version"] = list(sys.getwindowsversion()[:3])

    def environment(self, row):
        directory = str(row)
        return dict(
            self.env,
            HOME=directory,
            TMPDIR=directory,
            TMP=directory,
            TEMP=directory,
            LAYERFS_HOME=str(row / "home"),
        )

    def run(self, argv, cwd, env, deadline):
        try:
            return self.capture(
                argv,
                cwd=cwd,
                env=env,
                timeout=timeout_left(deadline),
                **({"stdin": subprocess.DEVNULL} if WINDOWS else {}),
            )
        except subprocess.TimeoutExpired as exc:
            reason = "child exceeded remaining wall budget"
            # Never expose partial caller output or guess which process hung.
            if argv[0] == str(self.bin) and argv[-1] == "du -s . && find . | wc -l":
                size = re.match(rb"\d+[ \t]+\.\r?\n", exc.stdout or b"")
                reason += " (du size line received)" if size else " (no complete du size line received)"
            raise TimeoutError(reason) from None

    def execute(self, cmd, folder, env, deadline):
        return self.run(
            [str(self.bin), "--noprofile", "--norc", "-o", "pipefail", "-c", cmd], folder, env, deadline
        )
