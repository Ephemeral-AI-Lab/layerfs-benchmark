"""Single Windows Branch through the native LayerFS CLI. No raw mount command."""

from __future__ import annotations

import ctypes as ct
import json
import os
import re
import subprocess
import time
from ctypes import wintypes as w
from pathlib import Path

from native_host import Blocked, Failure, timeout_left

CLOCK = time.perf_counter_ns
DRIVES = tuple(f"{chr(code)}:" for code in range(ord("Z"), ord("D") - 1, -1))
STORE = "tiny"
PROJECT = "tiny/read"
BOX = "desk"
WS = "desk:bench"


def win(name, ret, *args, lib="kernel32"):
    fn = getattr(ct.WinDLL(lib, use_last_error=True), name)
    fn.argtypes = args
    fn.restype = ret
    return fn


def ensure(value):
    if not value:
        raise ct.WinError(ct.get_last_error())
    return value


def volume(letter):
    query = win("QueryDosDeviceW", w.DWORD, w.LPCWSTR, w.LPWSTR, w.DWORD)
    buf = ct.create_unicode_buffer(32768)
    if query(letter, buf, len(buf)):
        return buf.value
    if ct.get_last_error() != 2:
        raise ct.WinError(ct.get_last_error())
    return None


def share(letter):
    query = win("WNetGetConnectionW", w.DWORD, w.LPCWSTR, w.LPWSTR, ct.POINTER(w.DWORD), lib="mpr")
    buf = ct.create_unicode_buffer(32768)
    size = w.DWORD(len(buf))
    result = query(letter, buf, ct.byref(size))
    if result:
        raise ct.WinError(result)
    return buf.value


def validate_share(letter, remote):
    if letter not in DRIVES:
        raise Failure("unexpected drive")
    ip = re.escape("127.0.0." + str(1 + DRIVES.index(letter)))
    if not re.fullmatch(rf"(?:\\\\{ip}\\|{ip}:/)[0-9a-f]{{32}}", remote.rstrip("\\/")):
        raise Failure("foreign mapping")


def available():
    import winreg

    mask = ensure(win("GetLogicalDrives", w.DWORD)())
    free = set()
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\MountedDevices") as mounts:
        for letter in DRIVES:
            if mask & (1 << (ord(letter[0]) - 65)) or volume(letter):
                continue
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Network\\" + letter[0]):
                    continue
            except FileNotFoundError:
                pass
            try:
                winreg.QueryValueEx(mounts, "\\DosDevices\\" + letter)
            except FileNotFoundError:
                free.add(letter)
    if not free:
        raise Blocked("no unreserved drive between D and Z")
    return frozenset(free)


def prerequisites(host):
    sysdir = Path(os.environ["SystemRoot"]) / "System32"
    missing = [name for name in ["mount.exe", "umount.exe"] if not (sysdir / name).is_file()]
    elevated = bool(win("IsUserAnAdmin", w.BOOL, lib="shell32")())
    host.info["client"] = {
        "missing": missing,
        "elevated": elevated,
        "nfsrdr_file": (sysdir / "drivers/nfsrdr.sys").is_file(),
    }
    issues = []
    if missing:
        issues.append("Windows Client for NFS missing " + ", ".join(missing))
    if elevated:
        issues.append("use a non-elevated Windows console")
    if issues:
        raise Blocked(" / ".join(issues))
    available()


class ProcessEntry(ct.Structure):
    _fields_ = [
        ("size", w.DWORD),
        ("usage", w.DWORD),
        ("pid", w.DWORD),
        ("heap", ct.c_size_t),
        ("module", w.DWORD),
        ("threads", w.DWORD),
        ("parent", w.DWORD),
        ("priority", w.LONG),
        ("flags", w.DWORD),
        ("name", w.WCHAR * 260),
    ]


class Memory(ct.Structure):
    _fields_ = [
        ("size", w.DWORD),
        ("faults", w.DWORD),
        ("peak", ct.c_size_t),
        ("rss", ct.c_size_t),
        ("other", ct.c_size_t * 6),
    ]


def close(handle):
    ensure(win("CloseHandle", w.BOOL, w.HANDLE)(handle))


def daemon_pids():
    snap = win("CreateToolhelp32Snapshot", w.HANDLE, w.DWORD, w.DWORD)(2, 0)
    if snap == ct.c_void_p(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        ids = set()
        item = ProcessEntry()
        item.size = ct.sizeof(item)
        params = (w.BOOL, w.HANDLE, ct.POINTER(ProcessEntry))
        more = win("Process32NextW", *params)
        ok = win("Process32FirstW", *params)(snap, ct.byref(item))
        while ok:
            if item.name.lower() == "layerfs-daemon.exe":
                ids.add(item.pid)
            ok = more(snap, ct.byref(item))
        if ct.get_last_error() != 18:
            raise ct.WinError(ct.get_last_error())
        return ids
    finally:
        close(snap)


class Daemon:
    """Read the dedicated daemon's lifetime high-water mark through one stable handle."""

    def __init__(self, pid, image):
        self.pid = pid
        self.handle = ensure(
            win("OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)(0x1000 | 0x10 | 0x100000, False, pid)
        )
        try:
            name = ct.create_unicode_buffer(32768)
            n = w.DWORD(len(name))
            query = win(
                "QueryFullProcessImageNameW", w.BOOL, w.HANDLE, w.DWORD, w.LPWSTR, ct.POINTER(w.DWORD)
            )
            ensure(query(self.handle, 0, name, ct.byref(n)))
            if Path(name.value).resolve(strict=True) != image:
                raise Failure("daemon executable mismatch")
        except BaseException:
            self.close()
            raise

    def sample(self):
        check = win("K32GetProcessMemoryInfo", w.BOOL, w.HANDLE, ct.POINTER(Memory), w.DWORD)
        item = Memory()
        item.size = ct.sizeof(item)
        ensure(check(self.handle, ct.byref(item), item.size))
        if not (0 < item.rss <= item.peak):
            raise Failure("invalid working set")
        return {"working_set_bytes": item.rss, "lifetime_peak_bytes": item.peak}

    def exited(self):
        return win("WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)(self.handle, 0) == 0

    def close(self):
        if self.handle:
            handle, self.handle = self.handle, None
            close(handle)


def new_daemon(before, expected, info):
    candidates = daemon_pids() - before
    public = info.get("daemon")
    if isinstance(public, dict) and type(public.get("pid")) is int:
        candidates &= {public["pid"]}
    if len(candidates) != 1:
        raise Failure("cannot identify exactly one newly started daemon")
    return Daemon(candidates.pop(), expected)


class Session:
    def __init__(self, host, work, env, row):
        self.host = host
        self.work = work
        self.env = env
        self.row = row
        self.bin = host.kit / "bin"
        self.owned = []
        self.pending = None
        self.monitor = None
        self.mapping = None

    def call(self, args, deadline, stage=None, query=False):
        label = ".".join(args[:2])
        phase = stage or label
        self.row["stage"] = phase
        attempt = {"op": label, "exit": None}
        left = timeout_left(deadline)
        if not query:
            self.pending = label
        self.row["calls"].append(attempt)
        begin = CLOCK()
        try:
            # No per-CLI kill job. Sandbox creation launches a persistent daemon.
            proc = subprocess.run(
                [self.bin / "layerfs.exe", *args],
                cwd=self.work,
                env=self.env,
                input=b"",
                capture_output=True,
                timeout=left,
                check=False,
            )
        except subprocess.TimeoutExpired:
            raise TimeoutError(label + " outcome uncertain") from None
        finally:
            attempt["ns"] = CLOCK() - begin
        attempt["exit"] = proc.returncode
        if proc.returncode:
            code = "unclassified"
            try:
                err = json.loads(proc.stderr)
                if isinstance(err, dict) and re.fullmatch(r"[A-Za-z]{1,48}", str(err.get("code", ""))):
                    code = err["code"]
            except ValueError:
                code = "unparsed"
            attempt["error"] = code
            raise Failure(f"{label} exit {proc.returncode} ({code})")
        value = json.loads(proc.stdout)
        if not isinstance(value, dict):
            raise Failure("invalid CLI response")
        if stage:
            self.row["observed_ns"][stage] = attempt["ns"]
        return value

    def prepare(self, source, deadline):
        self.free = available()
        if Path(self.env["LAYERFS_HOME"]).exists():
            raise Failure("home already exists")
        store = self.call(["store", "create", STORE], deadline)
        if (
            store.get("name") != STORE
            or store.get("machine") != "native"
            or store.get("profile") != "disposable"
        ):
            raise Failure("expected private native Disposable Store")
        self.owned.append("store")
        self.pending = None
        self.call(["project", "init", PROJECT, str(source)], deadline)
        self.pending = None
        self.call(["branch", "fork", PROJECT, "lane", "main"], deadline)
        self.pending = None
        pids = daemon_pids()
        obj = self.call(
            ["sandbox", "create", PROJECT, BOX, "native", "--kernel", "nfs", "--read-only"], deadline
        )
        if obj.get("name") != BOX or obj.get("route") != "nfs" or obj.get("read_only") is not True:
            raise Failure("wrong Sandbox or access mode")
        self.owned.append("sandbox")
        self.pending = None
        info = self.call(["sandbox", "get", BOX], deadline, query=True)
        if (
            info.get("project") != PROJECT
            or info.get("state") != "running"
            or info.get("route") != "nfs"
            or info.get("read_only") is not True
            or info.get("workspaces") != []
        ):
            raise Failure("unexpected Sandbox state")
        self.monitor = new_daemon(pids, self.bin / "layerfs-daemon.exe", info)
        self.row["rss"] = {"pid": self.monitor.pid, "ready_idle": self.monitor.sample()}
        timeout_left(deadline)

    def mount(self, deadline):
        item = self.call(["workspace", "mount", BOX, "lane", "--name", "bench"], deadline, "Mount")
        if (
            item.get("ws") != WS
            or item.get("kind") != "Mounted"
            or item.get("path") not in [d + "\\" for d in self.free]
        ):
            raise Failure("expected an owned drive-root Workspace")
        drive = item["path"][:2]
        remote = share(drive)
        validate_share(drive, remote)
        device = volume(drive)
        if not device:
            raise Failure("drive not attached")
        self.mapping = (drive, device, remote)
        self.owned.append("workspace")
        self.pending = None
        self.row["drive"] = drive
        return Path(item["path"])

    def finish(self, deadline):
        if self.pending:
            raise Failure(f"{self.pending} outcome uncertain, state retained")
        if "workspace" in self.owned:
            drive, device, remote = self.mapping
            if device != volume(drive) or remote != share(drive):
                raise Failure("drive mapping changed, state retained")
            result = self.call(["workspace", "unmount", WS], deadline, "Unmount")
            if result.get("kind") != "Unmounted" or volume(drive) is not None:
                raise Failure("unmount not confirmed")
            self.owned.pop()
            self.pending = None
            self.row["rss"]["unmounted_idle"] = self.monitor.sample()
        if "sandbox" in self.owned:
            result = self.call(["sandbox", "close", BOX], deadline)
            if (
                result.get("kind") != "Closed"
                or result.get("unknown") != []
                or result.get("left")
                or result.get("was_gone")
            ):
                raise Failure("sandbox release unconfirmed")
            if self.monitor and not self.monitor.exited():
                raise Failure("daemon exit unconfirmed")
            self.owned.pop()
            self.pending = None
        if "store" in self.owned:
            result = self.call(["store", "remove", STORE], deadline)
            if result.get("removed") != STORE:
                raise Failure("store release unconfirmed")
            self.owned.pop()
            self.pending = None

    def release(self):
        try:
            # Cleanup after a workload failure only. A pending mutation precludes replay.
            if self.pending or self.owned:
                self.finish(CLOCK() + 9_000_000_000)
        finally:
            self.row["retained"] = list(self.owned)
            self.row["uncertain"] = self.pending
            if self.monitor:
                self.monitor.close()
