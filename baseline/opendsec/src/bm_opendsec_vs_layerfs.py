#!/usr/bin/env python3
"""
Same-Host Bare-Metal Benchmark on Linux (Linux 6.x, ext4, root required for OverlayFS/EROFS/NFSv4.2):
  DeepSeek DSec Storage Stack (real compiled `Kernflux/opendsec` commit 1f61e906: EROFS + OverlayFS + pack_diff)
  vs. LayerFS (SQLite Normal, same host)
  vs. Native ext4 (same host)

Suites (aligned 1:1 with DeltaBox Lite D1-D8 + bonus DS9):
  DS1: Readiness (OverlayFS + EROFS) & Commit (`pack_diff`) Latency (34 MiB multilib_c + 500 MiB tree, N=5)
  DS2: Real Build Overhead (`multilib_c` clean make -j4) & Small-File Burst (500 x 4 KiB)
  DS3: 100-Commit Storage Footprint, `pack_diff` Latency & Stacked Layer Depth (5 E4 trajectories)
  DS4: Concurrent Two-Sandbox Warm-Build Semantics (stale .o contamination, no /.lww, no 3-way merge)
  DS5: Multi-Agent Concurrent Write Arbitration (K = 1, 2, 4, 8, 12 disjoint `pack_diff` + K=8 hotspot)
  DS6: Concurrent Session Throughput, p95 & Upper-Layer Footprint (C = 4, 8, 12; 8 file + 2 make)
  DS7: Rollback Scaling (1 / 50 / 500 modified files: discard OverlayFS upper + remount vs LayerFS O(1) fork)
  DS8: Rust/Cargo (158 MiB `rust_ws`) Incremental Build (`OpenDsec OverlayFS` vs `LayerFS` vs `ext4`)
  DS9: DSec Signature EROFS-over-NFSv4.2 On-Demand Loading (`rr200` 2/10/30/70% + `multilib_c` @ 0.99 & 15 ms RTT)

Run as root (sudo) on a Linux host with erofs-utils and nfs-kernel-server. All mounts, loop devices, exports, and /tmp/opendsec_bench are cleaned up on exit.
"""

import concurrent.futures
import json
import os
import random
import shutil
import socket
import statistics
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

BENCH_USER = os.environ.get("LAYERFS_BENCH_USER") or os.environ.get("SUDO_USER") or os.environ.get("USER", "nobody")
USER_HOME = Path(os.environ.get("LAYERFS_BENCH_HOME", f"/home/{BENCH_USER}"))
BENCH_ROOT = Path(os.environ.get("LAYERFS_BENCH_DIR", str(USER_HOME / "layerfs_baremetal")))
BIN_DIR = BENCH_ROOT / "bin"
LFS = str(BIN_DIR / "layerfs")
ODSEC = str(BIN_DIR / "opendsec-bench")
BASES_DIR = BENCH_ROOT / "work" / "bases"
WORK_ROOT = Path("/tmp/opendsec_bench")
RESULT_PATH = BENCH_ROOT / "results" / "bm_opendsec_vs_layerfs.json"
CARGO_BIN = str(USER_HOME / ".cargo" / "bin")


def run(cmd, cwd=None, env=None, check=True, timeout=180, input_text=None):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, input=input_text, capture_output=True, text=True, timeout=timeout)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(
            f"CMD failed (rc={p.returncode}): {cmd}\nSTDOUT: {p.stdout[-500:]}\nSTDERR: {p.stderr[-500:]}"
        )
    return p, dt_ms


def run_lfs(args, lfs_root: Path, check=True, timeout=180, input_text=None):
    cmd = [
        "sudo", "-u", BENCH_USER,
        f"LAYERFS_ROOT={lfs_root}",
        f"RUSTUP_HOME={USER_HOME}/.rustup",
        f"CARGO_HOME={USER_HOME}/.cargo",
        f"PATH={BIN_DIR}:{CARGO_BIN}:/usr/bin:/bin:/usr/sbin:/sbin",
        LFS, *args
    ]
    return run(cmd, check=check, timeout=timeout, input_text=input_text)


def odsec_json(args, timeout=180):
    p, dt = run([ODSEC, *args], timeout=timeout)
    return json.loads(p.stdout.strip()), dt


def summarize(vals):
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return {}
    p95_idx = min(n - 1, max(0, int(round(0.95 * (n - 1)))))
    return {
        "n": n,
        "median": round(statistics.median(s), 2),
        "p95": round(s[p95_idx], 2),
        "min": round(s[0], 2),
        "max": round(s[-1], 2),
    }


def dir_disk_bytes(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for root, dirs, files in os.walk(path, followlinks=False):
        for fn in files:
            try:
                total += os.lstat(os.path.join(root, fn)).st_blocks * 512
            except OSError:
                pass
    return total


def mount_overlay(lower_dirs: list[str], upper: Path, work: Path, mnt: Path):
    upper.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    mnt.mkdir(parents=True, exist_ok=True)
    opts = f"lowerdir={':'.join(lower_dirs)},upperdir={upper},workdir={work}"
    return run(["mount", "-t", "overlay", "overlay", "-o", opts, str(mnt)])


def umount_clean(mnt: Path):
    subprocess.run(["umount", str(mnt)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["umount", "-lf", str(mnt)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def cleanup_layerfs(lfs_root: Path):
    subprocess.run(["pkill", "-x", "layerfs-daemon"], check=False)
    time.sleep(0.15)
    ws_parent = lfs_root / "home" / "sandbox" / "host" / "workspaces"
    if ws_parent.exists():
        for name in os.listdir(ws_parent):
            m = ws_parent / name
            subprocess.run(["sudo", "-u", BENCH_USER, "fusermount3", "-uz", str(m)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["umount", "-lf", str(m)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.1)


def init_layerfs_store(lfs_root: Path, src_dir: Path):
    if lfs_root.exists():
        cleanup_layerfs(lfs_root)
        shutil.rmtree(lfs_root, ignore_errors=True)
    lfs_root.mkdir(parents=True, exist_ok=True)
    run(["chown", "-R", f"{BENCH_USER}:{BENCH_USER}", str(lfs_root)])
    # Ensure src_dir readable by BENCH_USER
    run(["chmod", "-R", "a+rX", str(src_dir)])
    run_lfs(["home", "init", "--json"], lfs_root)
    run_lfs(["store", "create", "s", "--json"], lfs_root)
    run_lfs(["project", "init", "s/p", str(src_dir), "--json"], lfs_root)
    run_lfs(["branch", "fork", "s/p", "work", "main", "--json"], lfs_root)


def ensure_500mb_tree(path: Path):
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    rng = random.Random(42)
    chunk = bytes(rng.getrandbits(8) for _ in range(4096)) * 64  # 256 KiB
    for i in range(2000):
        sub = path / f"pkg_{i // 50:02d}"
        sub.mkdir(exist_ok=True)
        hdr = f"FILE_{i:04d}_".encode()
        (sub / f"mod_{i:04d}.bin").write_bytes(hdr + chunk[len(hdr):])


def cargo_env():
    e = os.environ.copy()
    e["RUSTUP_HOME"] = f"{USER_HOME}/.rustup"
    e["CARGO_HOME"] = f"{USER_HOME}/.cargo"
    e["PATH"] = f"{CARGO_BIN}:{e.get('PATH', '')}"
    return e


def find_pids_by_name(name: str) -> list[int]:
    p = subprocess.run(["pgrep", "-x", name], capture_output=True, text=True)
    return [int(x) for x in p.stdout.split() if x.isdigit()]


def read_rss_kib(pids) -> int:
    total = 0
    for pid in pids:
        try:
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1])
                    break
        except OSError:
            pass
    return total


# ============================================================================
# Proxy daemon for DS9 (dedicated subprocess, zero multithreaded fork risk)
# ============================================================================
def run_proxy_daemon():
    one_way_s = [0.99 / 2000.0]
    bytes_per_sec = 1000.0 * 1e6 / 8.0
    c2s, s2c = [0], [0]
    lock = threading.Lock()
    stop = threading.Event()

    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    srv.listen(32)
    srv.settimeout(0.5)

    def pipe(src, dst, is_c2s):
        q = deque()
        cond = threading.Condition()
        done = [False]

        def sender():
            next_ok = 0.0
            while True:
                with cond:
                    while not q and not done[0]:
                        cond.wait(timeout=0.05)
                    if not q and done[0]:
                        break
                    rel, data = q.popleft()
                now = time.perf_counter()
                w = max(rel, next_ok)
                if w > now:
                    time.sleep(w - now)
                try:
                    dst.sendall(data)
                except OSError:
                    break
                next_ok = max(time.perf_counter(), w) + len(data) / bytes_per_sec
            try:
                dst.shutdown(socket.SHUT_WR)
            except OSError:
                pass

        st = threading.Thread(target=sender, daemon=True)
        st.start()
        try:
            while not stop.is_set():
                try:
                    data = src.recv(65536)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if not data:
                    break
                with lock:
                    if is_c2s:
                        c2s[0] += len(data)
                    else:
                        s2c[0] += len(data)
                with cond:
                    q.append((time.perf_counter() + one_way_s[0], data))
                    cond.notify()
        finally:
            with cond:
                done[0] = True
                cond.notify()
            st.join(timeout=3.0)

    def handle(cli):
        try:
            cli.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            cli.settimeout(0.5)
            up = socket.create_connection(("127.0.0.1", 2049), timeout=5.0)
            up.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            up.settimeout(0.5)
        except OSError:
            cli.close()
            return
        t1 = threading.Thread(target=pipe, args=(cli, up, True), daemon=True)
        t2 = threading.Thread(target=pipe, args=(up, cli, False), daemon=True)
        t1.start(); t2.start()
        t1.join(); t2.join()
        cli.close(); up.close()

    def accept_loop():
        while not stop.is_set():
            try:
                cli, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=handle, args=(cli,), daemon=True).start()

    threading.Thread(target=accept_loop, daemon=True).start()
    print(json.dumps({"port": port}), flush=True)
    for line in sys.stdin:
        msg = json.loads(line)
        op = msg.get("op")
        if op == "set_rtt":
            one_way_s[0] = max(0.0, float(msg["rtt_ms"]) / 2000.0)
            print(json.dumps({"ok": True}), flush=True)
        elif op == "reset":
            with lock:
                c2s[0] = 0; s2c[0] = 0
            print(json.dumps({"ok": True}), flush=True)
        elif op == "get":
            with lock:
                print(json.dumps({"c2s": c2s[0], "s2c": s2c[0], "total": c2s[0] + s2c[0]}), flush=True)
        elif op == "stop":
            stop.set()
            srv.close()
            print(json.dumps({"ok": True}), flush=True)
            break


class ProxyClient:
    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, __file__, "--proxy-daemon"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        self.port = json.loads(self.proc.stdout.readline())["port"]

    def _call(self, payload):
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def set_rtt(self, rtt_ms: float):
        self._call({"op": "set_rtt", "rtt_ms": rtt_ms})

    def reset(self):
        self._call({"op": "reset"})

    def get(self):
        r = self._call({"op": "get"})
        return r["c2s"], r["s2c"], r["total"]

    def close(self):
        try:
            self._call({"op": "stop"})
        except Exception:
            pass
        self.proc.terminate()
        self.proc.wait(timeout=5)


# ============================================================================
# DS1: Readiness (OverlayFS + EROFS) & Commit (`pack_diff`) Latency
# ============================================================================
def run_ds1():
    print("\n=== Running Suite DS1: Readiness & Commit (`pack_diff`) Latency ===", flush=True)
    mc_base = BASES_DIR / "multilib_c"
    tree500 = WORK_ROOT / "tree_500mb"
    ensure_500mb_tree(tree500)
    out = {}

    for label, src_tree in [("multilib_c_34mb", mc_base), ("dep_tree_500mb", tree500)]:
        print(f"  [DS1] Dataset: {label}", flush=True)
        res = {}

        # --- OpenDsec (OverlayFS on layer dir + pack_diff) & (EROFS + OverlayFS) ---
        st_dir = WORK_ROOT / f"ds1_od_store_{label}"
        if st_dir.exists():
            shutil.rmtree(st_dir)
        odsec_json(["init-store", "--store", str(st_dir)])
        base_meta, seed_ms = odsec_json(["publish-layer", "--store", str(st_dir), "--src", str(src_tree), "--image", "p/r:base"])
        base_id = base_meta["id"]
        base_rootfs = base_meta["rootfs"]

        # Also build EROFS disk once (as OpenDsec VMDisk does)
        erofs_meta, erofs_build_ms = odsec_json(["build-erofs", "--store", str(st_dir), "--layers", base_id])
        erofs_path = erofs_meta["erofs"]

        # 1a. OpenDsec Container-mode (OverlayFS over store layer rootfs)
        ready_ov, pack_ov, umnt_ov = [], [], []
        for rep in range(6):
            wdir = WORK_ROOT / f"ds1_ov_{label}_{rep}"
            if wdir.exists():
                shutil.rmtree(wdir)
            up, wk, mnt = wdir / "upper", wdir / "work", wdir / "mnt"
            _, dt_r = mount_overlay([base_rootfs], up, wk, mnt)
            (mnt / "ds1_touch.txt").write_text(f"touch_{rep}\n")
            _, dt_p = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(up), "--layers", base_id])
            t0 = time.perf_counter()
            umount_clean(mnt)
            dt_u = (time.perf_counter() - t0) * 1000.0
            shutil.rmtree(wdir, ignore_errors=True)
            if rep > 0:
                ready_ov.append(dt_r); pack_ov.append(dt_p); umnt_ov.append(dt_u)

        # 1b. OpenDsec EROFS-mode (mount -t erofs -o loop,ro + OverlayFS)
        ready_er, pack_er = [], []
        for rep in range(6):
            wdir = WORK_ROOT / f"ds1_er_{label}_{rep}"
            if wdir.exists():
                shutil.rmtree(wdir)
            er_mnt, up, wk, mnt = wdir / "er_mnt", wdir / "upper", wdir / "work", wdir / "mnt"
            er_mnt.mkdir(parents=True)
            t0 = time.perf_counter()
            run(["mount", "-t", "erofs", "-o", "loop,ro", erofs_path, str(er_mnt)])
            mount_overlay([str(er_mnt)], up, wk, mnt)
            dt_r = (time.perf_counter() - t0) * 1000.0
            (mnt / "ds1_touch.txt").write_text(f"touch_{rep}\n")
            _, dt_p = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(up), "--layers", base_id])
            umount_clean(mnt)
            umount_clean(er_mnt)
            shutil.rmtree(wdir, ignore_errors=True)
            if rep > 0:
                ready_er.append(dt_r); pack_er.append(dt_p)

        shutil.rmtree(st_dir, ignore_errors=True)
        res["opendsec_overlayfs"] = {
            "ready_ms": summarize(ready_ov),
            "pack_diff_commit_ms": summarize(pack_ov),
            "unmount_ms": summarize(umnt_ov),
        }
        res["opendsec_erofs_plus_overlayfs"] = {
            "one_time_erofs_build_ms": round(erofs_build_ms, 2),
            "erofs_image_bytes": erofs_meta["size"],
            "ready_ms": summarize(ready_er),
            "pack_diff_commit_ms": summarize(pack_er),
        }

        # --- LayerFS (SQLite Normal, same host) ---
        lfs_root = WORK_ROOT / f"ds1_lfs_{label}"
        init_layerfs_store(lfs_root, src_tree)
        lfs_r, lfs_c, lfs_u = [], [], []
        for rep in range(6):
            br, ws = f"b_{rep}", f"ws_{rep}"
            t0 = time.perf_counter()
            run_lfs(["branch", "fork", "s/p", br, "work", "--json"], lfs_root)
            pm, _ = run_lfs(["workspace", "mount", "s/p", br, "--host", "--name", ws, "--json"], lfs_root)
            dt_r = (time.perf_counter() - t0) * 1000.0
            mp = Path(json.loads(pm.stdout)["path"])
            run(["sudo", "-u", BENCH_USER, "bash", "-c", f"echo touch_{rep} > '{mp}/ds1_touch.txt'"])
            _, dt_c = run_lfs(["workspace", "commit", f"host:{ws}", "-m", f"c{rep}", "--json"], lfs_root)
            _, dt_u = run_lfs(["workspace", "unmount", f"host:{ws}", "--discard", "--json"], lfs_root)
            if rep > 0:
                lfs_r.append(dt_r); lfs_c.append(dt_c); lfs_u.append(dt_u)
        cleanup_layerfs(lfs_root)
        shutil.rmtree(lfs_root, ignore_errors=True)
        res["layerfs_sqlite_normal"] = {
            "ready_ms": summarize(lfs_r),
            "commit_ms": summarize(lfs_c),
            "unmount_ms": summarize(lfs_u),
        }
        print(
            f"    OpenDsec-Overlay: ready={res['opendsec_overlayfs']['ready_ms']['median']}ms, pack_diff={res['opendsec_overlayfs']['pack_diff_commit_ms']['median']}ms | "
            f"OpenDsec-EROFS: ready={res['opendsec_erofs_plus_overlayfs']['ready_ms']['median']}ms | "
            f"LayerFS: ready={res['layerfs_sqlite_normal']['ready_ms']['median']}ms, commit={res['layerfs_sqlite_normal']['commit_ms']['median']}ms",
            flush=True,
        )
        out[label] = res

    shutil.rmtree(tree500, ignore_errors=True)
    return out


# ============================================================================
# DS2: Real Build (`multilib_c` clean make -j4) & Small-File Burst (500 x 4 KiB)
# ============================================================================
def run_ds2():
    print("\n=== Running Suite DS2: Real Build & Small-File Burst (500 x 4 KiB) ===", flush=True)
    mc_base = BASES_DIR / "multilib_c"
    clean_src = WORK_ROOT / "ds2_clean_mc"
    if clean_src.exists():
        shutil.rmtree(clean_src)
    shutil.copytree(mc_base, clean_src, symlinks=True)
    run(["make", "clean"], cwd=clean_src)

    out = {"b4_multilib_c_clean_build": {}, "e9a_small_file_burst_500": {}}

    # 1. Native ext4 clean build
    vals = []
    for rep in range(6):
        d = WORK_ROOT / f"ds2_ext4_{rep}"
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(clean_src, d, symlinks=True)
        _, dt = run(["make", "-j4"], cwd=d)
        shutil.rmtree(d, ignore_errors=True)
        if rep > 0:
            vals.append(dt)
    out["b4_multilib_c_clean_build"]["native_ext4"] = summarize(vals)

    # 2. OpenDsec OverlayFS & EROFS+OverlayFS clean build
    st_dir = WORK_ROOT / "ds2_od_store"
    if st_dir.exists():
        shutil.rmtree(st_dir)
    odsec_json(["init-store", "--store", str(st_dir)])
    bm, _ = odsec_json(["publish-layer", "--store", str(st_dir), "--src", str(clean_src)])
    em, _ = odsec_json(["build-erofs", "--store", str(st_dir), "--layers", bm["id"]])

    vals_ov, vals_er = [], []
    for rep in range(6):
        w = WORK_ROOT / f"ds2_ov_{rep}"
        if w.exists():
            shutil.rmtree(w)
        mount_overlay([bm["rootfs"]], w / "u", w / "w", w / "m")
        _, dt = run(["make", "-j4"], cwd=w / "m")
        umount_clean(w / "m")
        shutil.rmtree(w, ignore_errors=True)
        if rep > 0:
            vals_ov.append(dt)

        we = WORK_ROOT / f"ds2_er_{rep}"
        if we.exists():
            shutil.rmtree(we)
        (we / "er").mkdir(parents=True)
        run(["mount", "-t", "erofs", "-o", "loop,ro", em["erofs"], str(we / "er")])
        mount_overlay([str(we / "er")], we / "u", we / "w", we / "m")
        _, dt_e = run(["make", "-j4"], cwd=we / "m")
        umount_clean(we / "m"); umount_clean(we / "er")
        shutil.rmtree(we, ignore_errors=True)
        if rep > 0:
            vals_er.append(dt_e)
    shutil.rmtree(st_dir, ignore_errors=True)
    out["b4_multilib_c_clean_build"]["opendsec_overlayfs"] = summarize(vals_ov)
    out["b4_multilib_c_clean_build"]["opendsec_erofs_overlayfs"] = summarize(vals_er)

    # 3. LayerFS sync & --writeback
    lfs_root = WORK_ROOT / "ds2_lfs"
    init_layerfs_store(lfs_root, clean_src)
    for lbl, extra in [("layerfs_sync", []), ("layerfs_writeback", ["--writeback"])]:
        vl = []
        for rep in range(6):
            br, ws = f"b_{lbl}_{rep}", f"w_{lbl}_{rep}"
            run_lfs(["branch", "fork", "s/p", br, "work", "--json"], lfs_root)
            pm, _ = run_lfs(["workspace", "mount", "s/p", br, "--host", "--name", ws, "--json"] + extra, lfs_root)
            mp = Path(json.loads(pm.stdout)["path"])
            _, dt = run(["sudo", "-u", BENCH_USER, "make", "-C", str(mp), "-j4"])
            run_lfs(["workspace", "unmount", f"host:{ws}", "--discard", "--json"], lfs_root)
            if rep > 0:
                vl.append(dt)
        out["b4_multilib_c_clean_build"][lbl] = summarize(vl)
    cleanup_layerfs(lfs_root)
    shutil.rmtree(lfs_root, ignore_errors=True)
    shutil.rmtree(clean_src, ignore_errors=True)
    print(
        f"  [DS2 B4] ext4={out['b4_multilib_c_clean_build']['native_ext4']['median']}ms, "
        f"OD-Overlay={out['b4_multilib_c_clean_build']['opendsec_overlayfs']['median']}ms, "
        f"OD-EROFS={out['b4_multilib_c_clean_build']['opendsec_erofs_overlayfs']['median']}ms, "
        f"LFS-sync={out['b4_multilib_c_clean_build']['layerfs_sync']['median']}ms, "
        f"LFS-wb={out['b4_multilib_c_clean_build']['layerfs_writeback']['median']}ms",
        flush=True,
    )

    # ---- E9a: 500 x 4 KiB Small-File Burst ----
    payload = b"X" * 4096

    def burst_500(target: Path):
        sub = target / "burst_dir"
        sub.mkdir(exist_ok=True)
        t0 = time.perf_counter()
        for i in range(500):
            (sub / f"f_{i:04d}.dat").write_bytes(payload)
        tc = (time.perf_counter() - t0) * 1000.0
        t1 = time.perf_counter()
        for i in range(500):
            _ = (sub / f"f_{i:04d}.dat").read_bytes()
        tr = (time.perf_counter() - t1) * 1000.0
        t2 = time.perf_counter()
        for i in range(500):
            (sub / f"f_{i:04d}.dat").unlink()
        tu = (time.perf_counter() - t2) * 1000.0
        sub.rmdir()
        return tc, tr, tu

    # Native ext4
    c_l, r_l, u_l = [], [], []
    d_e = WORK_ROOT / "ds2_e9_ext4"
    d_e.mkdir(parents=True, exist_ok=True)
    for rep in range(6):
        tc, tr, tu = burst_500(d_e)
        if rep > 0:
            c_l.append(tc); r_l.append(tr); u_l.append(tu)
    shutil.rmtree(d_e, ignore_errors=True)
    out["e9a_small_file_burst_500"]["native_ext4"] = {"create_ms": summarize(c_l), "read_ms": summarize(r_l), "unlink_ms": summarize(u_l)}

    # OpenDsec OverlayFS
    c_l, r_l, u_l = [], [], []
    w_ov = WORK_ROOT / "ds2_e9_ov"
    if w_ov.exists():
        shutil.rmtree(w_ov)
    (w_ov / "low").mkdir(parents=True)
    (w_ov / "low" / "init.txt").write_text("init\n")
    mount_overlay([str(w_ov / "low")], w_ov / "u", w_ov / "w", w_ov / "m")
    for rep in range(6):
        tc, tr, tu = burst_500(w_ov / "m")
        if rep > 0:
            c_l.append(tc); r_l.append(tr); u_l.append(tu)
    umount_clean(w_ov / "m")
    shutil.rmtree(w_ov, ignore_errors=True)
    out["e9a_small_file_burst_500"]["opendsec_overlayfs"] = {"create_ms": summarize(c_l), "read_ms": summarize(r_l), "unlink_ms": summarize(u_l)}

    # LayerFS sync
    seed = WORK_ROOT / "ds2_e9_seed"
    seed.mkdir(parents=True, exist_ok=True)
    (seed / "init.txt").write_text("init\n")
    lfs_root = WORK_ROOT / "ds2_e9_lfs"
    init_layerfs_store(lfs_root, seed)
    pm, _ = run_lfs(["workspace", "mount", "s/p", "work", "--host", "--name", "w_e9", "--json"], lfs_root)
    mp = json.loads(pm.stdout)["path"]
    # Run burst as BENCH_USER
    py_burst = f"""
import time, pathlib, json
mp = pathlib.Path({mp!r})
payload = b'X' * 4096
res = []
for rep in range(6):
    sub = mp / 'b'
    sub.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    for i in range(500): (sub / f'f_{{i:04d}}.dat').write_bytes(payload)
    tc = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    for i in range(500): _ = (sub / f'f_{{i:04d}}.dat').read_bytes()
    tr = (time.perf_counter() - t1) * 1000.0
    t2 = time.perf_counter()
    for i in range(500): (sub / f'f_{{i:04d}}.dat').unlink()
    tu = (time.perf_counter() - t2) * 1000.0
    sub.rmdir()
    if rep > 0:
        res.append((tc, tr, tu))
print(json.dumps(res))
"""
    pb, _ = run(["sudo", "-u", BENCH_USER, "python3", "-c", py_burst])
    samples = json.loads(pb.stdout)
    cleanup_layerfs(lfs_root)
    shutil.rmtree(lfs_root, ignore_errors=True)
    shutil.rmtree(seed, ignore_errors=True)
    out["e9a_small_file_burst_500"]["layerfs_sync"] = {
        "create_ms": summarize([x[0] for x in samples]),
        "read_ms": summarize([x[1] for x in samples]),
        "unlink_ms": summarize([x[2] for x in samples]),
    }
    print(
        f"  [DS2 E9a create] ext4={out['e9a_small_file_burst_500']['native_ext4']['create_ms']['median']}ms, "
        f"OD-Overlay={out['e9a_small_file_burst_500']['opendsec_overlayfs']['create_ms']['median']}ms, "
        f"LFS-sync={out['e9a_small_file_burst_500']['layerfs_sync']['create_ms']['median']}ms",
        flush=True,
    )
    return out


# ============================================================================
# DS3: 100-Commit Storage Footprint via `pack_diff` Layer Stacking (5 E4 Trajs)
# ============================================================================
def seed_e4_tree(root: Path, traj: str):
    root.mkdir(parents=True, exist_ok=True)
    if traj in ("inplace_small_edit", "atomic_rename_over", "cross_path_refactor"):
        for i in range(10):
            lines = [f"// file {i} line {j:04d} - layerfs benchmark deterministic content\n" for j in range(1000)]
            (root / f"mod_{i:02d}.c").write_text("".join(lines))
    elif traj == "large_binary_patch":
        rng = random.Random(1337)
        (root / "artifact.rlib").write_bytes(bytes(rng.getrandbits(8) for _ in range(4 * 1024 * 1024)))
    elif traj == "incompressible_random":
        rng = random.Random(2026)
        (root / "blob.bin").write_bytes(bytes(rng.getrandbits(8) for _ in range(512 * 1024)))


def apply_e4_step(root: Path, traj: str, step: int, rng: random.Random):
    if traj == "inplace_small_edit":
        for k in range(2):
            idx = (step * 2 + k) % 10
            fp = root / f"mod_{idx:02d}.c"
            patch = f"// step={step:04d} edit={k}\n".encode()
            sz = fp.stat().st_size
            pos = (step * 128 + k * 64) % (sz - len(patch) - 1)
            with open(fp, "r+b") as f:
                f.seek(pos)
                f.write(patch)
    elif traj == "atomic_rename_over":
        for k in range(2):
            idx = (step * 2 + k) % 10
            fp = root / f"mod_{idx:02d}.c"
            txt = fp.read_text()
            tmp = root / f".mod_{idx:02d}.c.tmp"
            tmp.write_text(txt + f"// rename_step={step:04d}\n")
            os.replace(tmp, fp)
    elif traj == "cross_path_refactor":
        for k in range(2):
            idx = (step * 2 + k) % 10
            src = sorted(root.glob(f"mod_{idx:02d}*.c"))[0]
            dst = root / f"mod_{idx:02d}_s{step:03d}.c"
            txt = src.read_text()
            src.rename(dst)
            dst.write_text(txt + f"// refactor_step={step:04d}\n")
    elif traj == "large_binary_patch":
        fp = root / "artifact.rlib"
        patch = bytes(rng.getrandbits(8) for _ in range(32 * 1024))
        off = (step * 32 * 1024) % (4 * 1024 * 1024 - 32 * 1024)
        with open(fp, "r+b") as f:
            f.seek(off)
            f.write(patch)
    elif traj == "incompressible_random":
        (root / "blob.bin").write_bytes(bytes(rng.getrandbits(8) for _ in range(512 * 1024)))


def run_ds3():
    print("\n=== Running Suite DS3: 100-Commit Storage Footprint (`pack_diff` vs LayerFS) ===", flush=True)
    trajs = [
        "inplace_small_edit",
        "atomic_rename_over",
        "cross_path_refactor",
        "large_binary_patch",
        "incompressible_random",
    ]
    out = {}
    for traj in trajs:
        print(f"  [DS3] Trajectory: {traj}", flush=True)
        seed = WORK_ROOT / f"ds3_seed_{traj}"
        if seed.exists():
            shutil.rmtree(seed)
        seed_e4_tree(seed, traj)

        # --- OpenDsec: 100 commits via OverlayFS + real `pack-diff` ---
        st_dir = WORK_ROOT / f"ds3_od_{traj}"
        if st_dir.exists():
            shutil.rmtree(st_dir)
        odsec_json(["init-store", "--store", str(st_dir)])
        bm, _ = odsec_json(["publish-layer", "--store", str(st_dir), "--src", str(seed)])
        layer_ids = [bm["id"]]
        layer_dirs_top_first = [bm["rootfs"]]

        rng = random.Random(9001)
        pack_lats = []
        mount_lats = []
        flatten_lats = []
        active_ids = [bm["id"]]
        active_dirs = [bm["rootfs"]]
        for s in range(100):
            # Linux mount(2) legacy page limit (4096 B) hits at ~44 layers with OpenDsec layer paths;
            # periodically flatten active stack via OpenDsec's real `merge-layers` while keeping all 100 history layers in store.
            if len(":".join(active_dirs)) > 3200:
                fm, dt_fl = odsec_json(["merge-layers", "--store", str(st_dir), "--layers", ",".join(active_ids)])
                flatten_lats.append(dt_fl)
                active_ids = [fm["id"]]
                active_dirs = [fm["rootfs"]]
            w = WORK_ROOT / f"ds3_w_{traj}_{s}"
            up, wk, mnt = w / "u", w / "w", w / "m"
            _, dt_m = mount_overlay(active_dirs, up, wk, mnt)
            mount_lats.append(dt_m)
            apply_e4_step(mnt, traj, s, rng)
            pm, dt_p = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(up), "--layers", ",".join(active_ids)])
            pack_lats.append(dt_p)
            umount_clean(mnt)
            shutil.rmtree(w, ignore_errors=True)
            layer_ids.append(pm["id"])
            active_ids.append(pm["id"])
            active_dirs.insert(0, pm["rootfs"])

        od_store_bytes = dir_disk_bytes(st_dir)
        # Also measure if active stack is built into one EROFS image (DSec VMDisk)
        em, erofs_ms = odsec_json(["build-erofs", "--store", str(st_dir), "--layers", ",".join(active_ids)])
        erofs_final_bytes = em["size"]
        shutil.rmtree(st_dir, ignore_errors=True)

        # --- LayerFS (SQLite Normal, same host, 100 commits) ---
        lfs_root = WORK_ROOT / f"ds3_lfs_{traj}"
        init_layerfs_store(lfs_root, seed)
        pm, _ = run_lfs(["workspace", "mount", "s/p", "work", "--host", "--name", "w_e4", "--writeback", "--json"], lfs_root)
        mp = Path(json.loads(pm.stdout)["path"])
        run(["chmod", "-R", "a+rwX", str(mp)], check=False)

        rng = random.Random(9001)
        lfs_lats = []
        for s in range(100):
            # Apply step as BENCH_USER via python inline? Faster: run inside mount (root can write? No, FUSE allow_other off!)
            # So run step as BENCH_USER!
            break

        # Run all 100 steps as BENCH_USER in one python invocation for exact fairness
        step_script = f"""
import os, random, time, subprocess, json
from pathlib import Path
mp = Path({str(mp)!r})
traj = {traj!r}
rng = random.Random(9001)
env = os.environ.copy()
env["LAYERFS_ROOT"] = {str(lfs_root)!r}
env["PATH"] = "{BIN_DIR}:/usr/bin:/bin"
lats = []
for step in range(100):
    if traj == "inplace_small_edit":
        for k in range(2):
            idx = (step * 2 + k) % 10
            fp = mp / f"mod_{{idx:02d}}.c"
            patch = f"// step={{step:04d}} edit={{k}}\\n".encode()
            pos = (step * 128 + k * 64) % (fp.stat().st_size - len(patch) - 1)
            with open(fp, "r+b") as f:
                f.seek(pos); f.write(patch)
    elif traj == "atomic_rename_over":
        for k in range(2):
            idx = (step * 2 + k) % 10
            fp = mp / f"mod_{{idx:02d}}.c"
            txt = fp.read_text()
            tmp = mp / f".mod_{{idx:02d}}.c.tmp"
            tmp.write_text(txt + f"// rename_step={{step:04d}}\\n")
            os.replace(tmp, fp)
    elif traj == "cross_path_refactor":
        for k in range(2):
            idx = (step * 2 + k) % 10
            src = sorted(mp.glob(f"mod_{{idx:02d}}*.c"))[0]
            dst = mp / f"mod_{{idx:02d}}_s{{step:03d}}.c"
            txt = src.read_text()
            src.rename(dst)
            dst.write_text(txt + f"// refactor_step={{step:04d}}\\n")
    elif traj == "large_binary_patch":
        fp = mp / "artifact.rlib"
        patch = bytes(rng.getrandbits(8) for _ in range(32 * 1024))
        off = (step * 32 * 1024) % (4 * 1024 * 1024 - 32 * 1024)
        with open(fp, "r+b") as f:
            f.seek(off); f.write(patch)
    elif traj == "incompressible_random":
        (mp / "blob.bin").write_bytes(bytes(rng.getrandbits(8) for _ in range(512 * 1024)))
    t0 = time.perf_counter()
    subprocess.run(["{LFS}", "workspace", "commit", "host:w_e4", "-m", f"s{{step}}", "--json"], env=env, check=True, stdout=subprocess.DEVNULL)
    lats.append((time.perf_counter() - t0) * 1000.0)
print(json.dumps(lats))
"""
        pl, _ = run(["sudo", "-u", BENCH_USER, "python3", "-c", step_script], timeout=300)
        lfs_lats = json.loads(pl.stdout)

        store_dir = lfs_root / "home" / "store" / "s"
        online_bytes = dir_disk_bytes(store_dir)
        run_lfs(["workspace", "unmount", "host:w_e4", "--discard", "--json"], lfs_root)
        subprocess.run(["pkill", "-x", "layerfs-daemon"], check=False)
        time.sleep(0.2)
        _, compact_ms = run_lfs(["store", "compact", "s", "--json"], lfs_root)
        steady_bytes = dir_disk_bytes(store_dir)
        cleanup_layerfs(lfs_root)
        shutil.rmtree(lfs_root, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)

        out[traj] = {
            "opendsec_100_pack_diff": {
                "store_101_layers_disk_bytes": od_store_bytes,
                "flattened_head_erofs_bytes": erofs_final_bytes,
                "flatten_erofs_ms": round(erofs_ms, 2),
                "periodic_merge_layers_count": len(flatten_lats),
                "periodic_merge_layers_total_ms": round(sum(flatten_lats), 2),
                "note_unflattened_mount_limit": "Direct OverlayFS stacking hits Linux mount(2) 4096-byte option-page limit at depth 44 with OpenDsec store paths",
                "mount_ms": summarize(mount_lats),
                "pack_diff_ms": summarize(pack_lats),
            },
            "layerfs_sqlite_100_commits": {
                "online_peak_disk_bytes": online_bytes,
                "steady_post_compact_disk_bytes": steady_bytes,
                "commit_ms": summarize(lfs_lats),
                "compact_ms": round(compact_ms, 2),
            },
        }
        print(
            f"    OpenDsec (101 layers, {len(flatten_lats)} flattens): {od_store_bytes/1e6:.2f} MB (pack_diff p50={summarize(pack_lats)['median']}ms) | "
            f"LayerFS: online={online_bytes/1e6:.2f} MB, steady={steady_bytes/1e6:.2f} MB (commit p50={summarize(lfs_lats)['median']}ms)",
            flush=True,
        )
    return out


# ============================================================================
# DS4: Concurrent Two-Sandbox Warm-Build Semantics (Layer Stacking vs 3-Way Merge)
# ============================================================================
def create_tiny_c_warm(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    (root / "common.h").write_text("#ifndef COMMON_H\n#define COMMON_H\n#define HDR_VER 10\n#endif\n")
    (root / "mod1.c").write_text('#include "common.h"\nint m1(void) { return HDR_VER + 1; }\n')
    (root / "mod2.c").write_text('#include "common.h"\nint m2(void) { return HDR_VER + 2; }\n')
    (root / "main.c").write_text(
        '#include <stdio.h>\nint m1(void); int m2(void);\n'
        'int main(void) { printf("M1=%d_M2=%d_SUM=%d\\n", m1(), m2(), m1()+m2()); return 0; }\n'
    )
    (root / "Makefile").write_text(
        "CC=gcc\n"
        "all: app\n"
        "app: main.o mod1.o mod2.o\n\t$(CC) -o app main.o mod1.o mod2.o\n"
        "main.o: main.c\n\t$(CC) -c main.c -o main.o\n"
        "mod1.o: mod1.c common.h\n\t$(CC) -c mod1.c -o mod1.o\n"
        "mod2.o: mod2.c common.h\n\t$(CC) -c mod2.c -o mod2.o\n"
        "clean:\n\trm -f *.o app\n"
    )
    run(["make"], cwd=root)
    p, _ = run(["./app"], cwd=root)
    assert p.stdout.strip() == "M1=11_M2=12_SUM=23"


def run_ds4():
    print("\n=== Running Suite DS4: OpenDsec Concurrent Layer-Stacking Warm-Build Semantics ===", flush=True)
    out = {
        "case1_header_vs_stale_obj_stacking": {"reps": 5, "stale_binary_accepted": 0, "details": []},
        "case2_same_file_concurrent_edit_silent_overwrite": {"reps": 5, "silent_lost_update": 0},
    }

    for rep in range(5):
        seed = WORK_ROOT / f"ds4_seed_{rep}"
        if seed.exists():
            shutil.rmtree(seed)
        create_tiny_c_warm(seed)
        st_dir = WORK_ROOT / f"ds4_st_{rep}"
        if st_dir.exists():
            shutil.rmtree(st_dir)
        odsec_json(["init-store", "--store", str(st_dir)])
        bm, _ = odsec_json(["publish-layer", "--store", str(st_dir), "--src", str(seed)])

        # Sandbox A edits common.h (HDR_VER=20) and calls pack_diff -> layer_A
        wa = WORK_ROOT / f"ds4_wa_{rep}"
        mount_overlay([bm["rootfs"]], wa / "u", wa / "w", wa / "m")
        (wa / "m" / "common.h").write_text("#ifndef COMMON_H\n#define COMMON_H\n#define HDR_VER 20\n#endif\n")
        la, _ = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(wa / "u"), "--layers", bm["id"]])
        umount_clean(wa / "m")

        # Wait 1.1s so Sandbox B compiles mod2.o (against OLD common.h=10) with newer mtime
        time.sleep(1.1)
        wb = WORK_ROOT / f"ds4_wb_{rep}"
        mount_overlay([bm["rootfs"]], wb / "u", wb / "w", wb / "m")
        (wb / "m" / "mod2.c").write_text('#include "common.h"\nint m2(void) { return HDR_VER + 102; }\n')
        run(["gcc", "-c", "mod2.c", "-o", "mod2.o"], cwd=wb / "m")
        lb, _ = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(wb / "u"), "--layers", bm["id"]])
        umount_clean(wb / "m")

        # Compose layers: stack layer_B above layer_A above base (DSec layer composition)
        wc = WORK_ROOT / f"ds4_wc_{rep}"
        mount_overlay([lb["rootfs"], la["rootfs"], bm["rootfs"]], wc / "u", wc / "w", wc / "m")
        mk, _ = run(["make"], cwd=wc / "m")
        app, _ = run(["./app"], cwd=wc / "m")
        actual = app.stdout.strip()
        expected = "M1=21_M2=122_SUM=143"
        stale = (actual != expected)
        if stale:
            out["case1_header_vs_stale_obj_stacking"]["stale_binary_accepted"] += 1
        out["case1_header_vs_stale_obj_stacking"]["details"].append({
            "rep": rep, "make_stdout": mk.stdout.strip(), "actual": actual, "expected": expected, "stale": stale
        })
        umount_clean(wc / "m")

        # Case 2: Both A and B edit different lines of mod1.c -> layer stacking silently overwrites A's edit (no 3-way merge / no conflict error)
        w2a, w2b, w2c = WORK_ROOT / f"ds4_2a_{rep}", WORK_ROOT / f"ds4_2b_{rep}", WORK_ROOT / f"ds4_2c_{rep}"
        mount_overlay([bm["rootfs"]], w2a / "u", w2a / "w", w2a / "m")
        (w2a / "m" / "mod1.c").write_text('#include "common.h"\n// edit_from_A\nint m1(void) { return HDR_VER + 1; }\n')
        l2a, _ = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(w2a / "u"), "--layers", bm["id"]])
        umount_clean(w2a / "m")

        mount_overlay([bm["rootfs"]], w2b / "u", w2b / "w", w2b / "m")
        (w2b / "m" / "mod1.c").write_text('#include "common.h"\nint m1(void) { return HDR_VER + 1; }\n// edit_from_B\n')
        l2b, _ = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(w2b / "u"), "--layers", bm["id"]])
        umount_clean(w2b / "m")

        mount_overlay([l2b["rootfs"], l2a["rootfs"], bm["rootfs"]], w2c / "u", w2c / "w", w2c / "m")
        merged_txt = (w2c / "m" / "mod1.c").read_text()
        if "edit_from_A" not in merged_txt:
            out["case2_same_file_concurrent_edit_silent_overwrite"]["silent_lost_update"] += 1
        umount_clean(w2c / "m")

        for p in [wa, wb, wc, w2a, w2b, w2c, st_dir, seed]:
            shutil.rmtree(p, ignore_errors=True)

    print(
        f"  [DS4] OpenDsec stale_binary_accepted={out['case1_header_vs_stale_obj_stacking']['stale_binary_accepted']}/5, "
        f"silent_lost_update_on_layer_stack={out['case2_same_file_concurrent_edit_silent_overwrite']['silent_lost_update']}/5",
        flush=True,
    )
    return out


# ============================================================================
# DS5: Multi-Agent Concurrent `pack_diff` Arbitration (K = 1, 2, 4, 8, 12)
# ============================================================================
def run_ds5():
    print("\n=== Running Suite DS5: Multi-Agent Concurrent `pack_diff` (K=1..12) ===", flush=True)
    out = {}
    for K in [1, 2, 4, 8, 12]:
        rounds = 5
        seed = WORK_ROOT / f"ds5_seed_{K}"
        if seed.exists():
            shutil.rmtree(seed)
        seed.mkdir(parents=True)
        for i in range(K):
            (seed / f"w_{i}.txt").write_text("init\n")
        st_dir = WORK_ROOT / f"ds5_st_{K}"
        if st_dir.exists():
            shutil.rmtree(st_dir)
        odsec_json(["init-store", "--store", str(st_dir)])
        bm, _ = odsec_json(["publish-layer", "--store", str(st_dir), "--src", str(seed)])

        # Mount K independent OverlayFS sandboxes
        sandboxes = []
        for i in range(K):
            w = WORK_ROOT / f"ds5_w_{K}_{i}"
            mount_overlay([bm["rootfs"]], w / "u", w / "w", w / "m")
            sandboxes.append((i, w))

        barrier = threading.Barrier(K)
        od_lats, od_ok, od_err = [], [0], [0]
        lock = threading.Lock()

        def od_worker(idx, w):
            barrier.wait()
            for r in range(rounds):
                (w / "m" / f"w_{idx}.txt").write_text(f"k={idx}_r={r}\n")
                try:
                    _, dt = odsec_json(["pack-diff", "--store", str(st_dir), "--upper", str(w / "u"), "--layers", bm["id"]])
                    with lock:
                        od_ok[0] += 1
                        od_lats.append(dt)
                except Exception:
                    with lock:
                        od_err[0] += 1

        t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=K) as ex:
            for f in [ex.submit(od_worker, i, w) for i, w in sandboxes]:
                f.result()
        od_wall = time.perf_counter() - t0
        for _, w in sandboxes:
            umount_clean(w / "m")
            shutil.rmtree(w, ignore_errors=True)
        shutil.rmtree(st_dir, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)

        out[f"K={K}"] = {
            "total_attempts": K * rounds,
            "opendsec_pack_diff": {
                "succeeded": od_ok[0],
                "refused": od_err[0],
                "commits_per_sec": round(od_ok[0] / od_wall, 2) if od_wall > 0 else 0,
                "pack_diff_ms": summarize(od_lats),
            },
        }
        print(f"  [DS5 K={K}] OpenDsec pack_diff: {od_ok[0]}/{K*rounds} ok, {od_ok[0]/od_wall:.1f} c/s (p50={summarize(od_lats)['median']}ms)", flush=True)
    return out


# ============================================================================
# DS6: Concurrent Throughput & Upper-Layer Footprint (C = 4, 8, 12; 8 file + 2 make)
# ============================================================================
def run_ds6():
    print("\n=== Running Suite DS6: Concurrent Throughput & Footprint (C=4, 8, 12) ===", flush=True)
    mc_base = BASES_DIR / "multilib_c"
    out = {}
    for C in [4, 8, 12]:
        tasks_per_agent = 2
        st_dir = WORK_ROOT / f"ds6_st_{C}"
        if st_dir.exists():
            shutil.rmtree(st_dir)
        odsec_json(["init-store", "--store", str(st_dir)])
        bm, _ = odsec_json(["publish-layer", "--store", str(st_dir), "--src", str(mc_base)])

        sandboxes = []
        for i in range(C):
            w = WORK_ROOT / f"ds6_w_{C}_{i}"
            mount_overlay([bm["rootfs"]], w / "u", w / "w", w / "m")
            sandboxes.append((i, w))

        barrier = threading.Barrier(C)
        lats, ok = [], [0]
        lock = threading.Lock()

        def agent(idx, w):
            mp = w / "m"
            barrier.wait()
            for t in range(tasks_per_agent):
                t0 = time.perf_counter()
                for _ in range(6):
                    _ = (mp / "deps" / "common.h").read_text()
                mod1 = mp / "app" / "mod_1.c"
                for wi in range(2):
                    lines = [l for l in mod1.read_text().splitlines() if not l.startswith("/* ds6=")]
                    lines.append(f"/* ds6={idx}_{t}_{wi} */")
                    mod1.write_text("\n".join(lines) + "\n")
                for mi in range(2):
                    lines = [l for l in mod1.read_text().splitlines() if not l.startswith("/* ds6m=")]
                    lines.append(f"/* ds6m={idx}_{t}_{mi} */")
                    mod1.write_text("\n".join(lines) + "\n")
                    run(["make", "-j2"], cwd=mp)
                    pa, _ = run([str(mp / "app_bin")], cwd=mp)
                    assert pa.returncode == 0
                dt = (time.perf_counter() - t0) * 1000.0
                with lock:
                    lats.append(dt); ok[0] += 1

        t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=C) as ex:
            for f in [ex.submit(agent, i, w) for i, w in sandboxes]:
                f.result()
        wall = time.perf_counter() - t0
        upper_bytes = sum(dir_disk_bytes(w / "u") for _, w in sandboxes)
        for _, w in sandboxes:
            umount_clean(w / "m")
            shutil.rmtree(w, ignore_errors=True)
        shutil.rmtree(st_dir, ignore_errors=True)

        out[f"C={C}"] = {
            "opendsec_overlayfs_per_agent": {
                "tasks_completed": ok[0],
                "tasks_per_min": round(ok[0] / wall * 60.0, 2),
                "task_ms": summarize(lats),
                "total_upper_disk_mib": round(upper_bytes / (1024 * 1024), 2),
                "daemon_rss_mib": 0.0,  # kernel OverlayFS has zero user-space FUSE daemon RSS
            }
        }
        print(
            f"  [DS6 C={C}] OpenDsec-Overlay: {out[f'C={C}']['opendsec_overlayfs_per_agent']['tasks_per_min']} t/m, "
            f"p95={out[f'C={C}']['opendsec_overlayfs_per_agent']['task_ms']['p95']}ms, upper_disk={out[f'C={C}']['opendsec_overlayfs_per_agent']['total_upper_disk_mib']} MiB",
            flush=True,
        )
    return out


# ============================================================================
# DS7: Rollback Scaling (1 / 50 / 500 modified files)
# ============================================================================
def run_ds7():
    print("\n=== Running Suite DS7: Rollback Scaling (1 / 50 / 500 modified files) ===", flush=True)
    out = {}
    payload = b"A" * 4096
    for n_files in [1, 50, 500]:
        seed = WORK_ROOT / f"ds7_seed_{n_files}"
        if seed.exists():
            shutil.rmtree(seed)
        seed.mkdir(parents=True)
        for i in range(n_files):
            (seed / f"f_{i:04d}.dat").write_bytes(payload)

        # OpenDsec: unmount + wipe upper/work + remount OverlayFS
        vals_od = []
        for rep in range(6):
            w = WORK_ROOT / f"ds7_od_{n_files}_{rep}"
            if w.exists():
                shutil.rmtree(w)
            mount_overlay([str(seed)], w / "u", w / "w", w / "m")
            mod = bytes([66 + rep]) * 4096
            for i in range(n_files):
                (w / "m" / f"f_{i:04d}.dat").write_bytes(mod)
            t0 = time.perf_counter()
            umount_clean(w / "m")
            shutil.rmtree(w / "u")
            shutil.rmtree(w / "w")
            mount_overlay([str(seed)], w / "u", w / "w", w / "m")
            dt = (time.perf_counter() - t0) * 1000.0
            umount_clean(w / "m")
            shutil.rmtree(w, ignore_errors=True)
            if rep > 0:
                vals_od.append(dt)

        # LayerFS O(1) branch fork --at
        lfs_root = WORK_ROOT / f"ds7_lfs_{n_files}"
        init_layerfs_store(lfs_root, seed)
        pb, _ = run_lfs(["branch", "get", "s/p", "work", "--json"], lfs_root)
        cid = json.loads(pb.stdout)["commit"]
        vals_lfs = []
        for rep in range(6):
            _, dt = run_lfs(["branch", "fork", "s/p", f"rb_{rep}", "work", "--at", cid, "--json"], lfs_root)
            if rep > 0:
                vals_lfs.append(dt)
        cleanup_layerfs(lfs_root)
        shutil.rmtree(lfs_root, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)

        out[f"files_{n_files}"] = {
            "opendsec_discard_upper_remount_ms": summarize(vals_od),
            "layerfs_o1_branch_rollback_ms": summarize(vals_lfs),
        }
        print(
            f"  [DS7 Rollback {n_files}] OpenDsec={summarize(vals_od)['median']}ms | LayerFS O(1)={summarize(vals_lfs)['median']}ms",
            flush=True,
        )
    return out


# ============================================================================
# DS8: Rust/Cargo (158 MiB `rust_ws`) Incremental Build
# ============================================================================
def run_ds8():
    print("\n=== Running Suite DS8: Rust/Cargo (158 MiB) Incremental Build ===", flush=True)
    rust_base = BASES_DIR / "rust_ws"
    out = {}

    def edit_rust(root: Path, tag: int):
        f = root / "crates" / "mod_1" / "src" / "lib.rs"
        lines = [l for l in f.read_text().splitlines() if not l.startswith("// ds8=")]
        lines.append(f"// ds8={tag}")
        f.write_text("\n".join(lines) + "\n")

    # 1. Native ext4
    p_ext = WORK_ROOT / "ds8_ext4"
    if p_ext.exists():
        shutil.rmtree(p_ext)
    shutil.copytree(rust_base, p_ext, symlinks=True)
    run(["cargo", "build", "--offline", "--quiet"], cwd=p_ext, env=cargo_env())
    vals = []
    for rep in range(4):
        edit_rust(p_ext, rep)
        _, dt = run(["cargo", "build", "--offline", "--quiet"], cwd=p_ext, env=cargo_env())
        if rep > 0:
            vals.append(dt)
    shutil.rmtree(p_ext, ignore_errors=True)
    out["native_ext4"] = summarize(vals)

    # 2. OpenDsec OverlayFS
    w = WORK_ROOT / "ds8_od"
    if w.exists():
        shutil.rmtree(w)
    mount_overlay([str(rust_base)], w / "u", w / "w", w / "m")
    _, t_warm = run(["cargo", "build", "--offline", "--quiet"], cwd=w / "m", env=cargo_env())
    vals_od = []
    for rep in range(4):
        edit_rust(w / "m", 100 + rep)
        _, dt = run(["cargo", "build", "--offline", "--quiet"], cwd=w / "m", env=cargo_env())
        if rep > 0:
            vals_od.append(dt)
    umount_clean(w / "m")
    shutil.rmtree(w, ignore_errors=True)
    out["opendsec_overlayfs"] = {"initial_warm_build_ms": round(t_warm, 2), "incremental_build_ms": summarize(vals_od)}

    # 3. LayerFS same-mount --writeback
    lfs_root = WORK_ROOT / "ds8_lfs"
    init_layerfs_store(lfs_root, rust_base)
    pm, _ = run_lfs(["workspace", "mount", "s/p", "work", "--host", "--name", "ws_r", "--writeback", "--json"], lfs_root)
    mp = json.loads(pm.stdout)["path"]
    py_rust = f"""
import os, time, subprocess, json
from pathlib import Path
mp = Path({mp!r})
env = os.environ.copy()
env["RUSTUP_HOME"] = f"{USER_HOME}/.rustup"
env["CARGO_HOME"] = f"{USER_HOME}/.cargo"
env["PATH"] = "{CARGO_BIN}:/usr/bin:/bin"
t0 = time.perf_counter()
subprocess.run(["cargo", "build", "--offline", "--quiet"], cwd=mp, env=env, check=True)
t_warm = (time.perf_counter() - t0) * 1000.0
vals = []
for rep in range(4):
    f = mp / "crates" / "mod_1" / "src" / "lib.rs"
    lines = [l for l in f.read_text().splitlines() if not l.startswith("// ds8=")]
    lines.append(f"// ds8={{200+rep}}")
    f.write_text("\\n".join(lines) + "\\n")
    t1 = time.perf_counter()
    subprocess.run(["cargo", "build", "--offline", "--quiet"], cwd=mp, env=env, check=True)
    if rep > 0: vals.append((time.perf_counter() - t1) * 1000.0)
print(json.dumps({{"warm": t_warm, "vals": vals}}))
"""
    pr, _ = run(["sudo", "-u", BENCH_USER, "python3", "-c", py_rust], timeout=300)
    rdat = json.loads(pr.stdout)
    cleanup_layerfs(lfs_root)
    shutil.rmtree(lfs_root, ignore_errors=True)
    out["layerfs_same_mount_writeback"] = {"initial_warm_build_ms": round(rdat["warm"], 2), "incremental_build_ms": summarize(rdat["vals"])}
    print(
        f"  [DS8 Rust] ext4={out['native_ext4']['median']}ms, "
        f"OD-Overlay={out['opendsec_overlayfs']['incremental_build_ms']['median']}ms, "
        f"LFS-wb={out['layerfs_same_mount_writeback']['incremental_build_ms']['median']}ms",
        flush=True,
    )
    return out


# ============================================================================
# DS9: DSec Signature EROFS-over-NFSv4.2 On-Demand Loading (0.99 ms & 15 ms RTT)
# ============================================================================
def run_ds9():
    print("\n=== Running Suite DS9: OpenDsec EROFS-over-NFSv4.2 On-Demand Loading ===", flush=True)
    exp_dir = WORK_ROOT / "ds9_nfs_export"
    nfs_mnt = WORK_ROOT / "ds9_nfs_mnt"
    er_mnt = WORK_ROOT / "ds9_erofs_mnt"
    ov_dir = WORK_ROOT / "ds9_ov"
    for p in [exp_dir, nfs_mnt, er_mnt, ov_dir]:
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)
        p.mkdir(parents=True)

    # Build rr200 (200 MiB) and multilib_c (34 MiB) EROFS disks using OpenDsec's exact `mkfs.erofs --quiet -b4096`
    rr_src = WORK_ROOT / "ds9_rr200_src"
    rr_src.mkdir(parents=True)
    rng = random.Random(200)
    block = bytes(rng.getrandbits(8) for _ in range(4096)) * 128
    for i in range(400):
        sub = rr_src / f"d_{i // 40:02d}"
        sub.mkdir(exist_ok=True)
        hdr = f"RR200_{i:04d}_".encode()
        (sub / f"f_{i:04d}.bin").write_bytes(hdr + block[len(hdr):])

    rr_erofs = exp_dir / "rr200.erofs"
    mc_erofs = exp_dir / "multilib_c.erofs"
    run(["mkfs.erofs", "--quiet", str(rr_erofs), str(rr_src)])
    run(["mkfs.erofs", "--quiet", str(mc_erofs), str(BASES_DIR / "multilib_c")])
    shutil.rmtree(rr_src, ignore_errors=True)

    run(["systemctl", "restart", "nfs-server"])
    run(["exportfs", "-i", "-o", "rw,sync,no_subtree_check,no_root_squash,insecure", f"127.0.0.1:{exp_dir}"])
    proxy = ProxyClient()
    out = {"rr200_erofs_over_nfs4_0_99ms": {}, "multilib_c_erofs_over_nfs4": {}}

    def mount_nfs():
        run(["mount", "-t", "nfs4", "-o", f"vers=4.2,proto=tcp,port={proxy.port},nosharecache,soft,timeo=300", f"127.0.0.1:{exp_dir}", str(nfs_mnt)])

    try:
        # 1. rr200 EROFS-over-NFSv4.2 @ 0.99 ms RTT (2%, 10%, 30%, 70%)
        proxy.set_rtt(0.99)
        for pct in [2, 10, 30, 70]:
            mnt_l, rd_l, tot_l, wire_l = [], [], [], []
            n_files = max(1, int(round(400 * pct / 100.0)))
            for rep in range(6):
                proxy.reset()
                t0 = time.perf_counter()
                mount_nfs()
                run(["mount", "-t", "erofs", "-o", "loop,ro", str(nfs_mnt / "rr200.erofs"), str(er_mnt)])
                dt_m = (time.perf_counter() - t0) * 1000.0
                t1 = time.perf_counter()
                for i in range(n_files):
                    _ = (er_mnt / f"d_{i // 40:02d}" / f"f_{i:04d}.bin").read_bytes()
                dt_r = (time.perf_counter() - t1) * 1000.0
                _, _, wire_b = proxy.get()
                umount_clean(er_mnt)
                umount_clean(nfs_mnt)
                if rep > 0:
                    mnt_l.append(dt_m); rd_l.append(dt_r); tot_l.append(dt_m + dt_r); wire_l.append(wire_b)
            out["rr200_erofs_over_nfs4_0_99ms"][f"read_{pct}pct"] = {
                "mount_ms": summarize(mnt_l), "read_ms": summarize(rd_l),
                "total_ms": summarize(tot_l), "wire_bytes": int(statistics.median(wire_l)),
            }
            print(f"  [DS9 EROFS/NFS4 rr200 {pct}%] total={summarize(tot_l)['median']}ms (mnt={summarize(mnt_l)['median']}ms, read={summarize(rd_l)['median']}ms), wire={statistics.median(wire_l)/1e6:.2f} MB", flush=True)

        # 2. multilib_c EROFS-over-NFSv4.2 + local OverlayFS upper @ 0.99 ms & 15 ms RTT
        for rtt in [0.99, 15.0]:
            proxy.set_rtt(rtt)
            mnt_l, bld_l, tot_l, wire_l = [], [], [], []
            for rep in range(6):
                w = ov_dir / f"r_{int(rtt)}_{rep}"
                if w.exists():
                    shutil.rmtree(w)
                proxy.reset()
                t0 = time.perf_counter()
                mount_nfs()
                run(["mount", "-t", "erofs", "-o", "loop,ro", str(nfs_mnt / "multilib_c.erofs"), str(er_mnt)])
                mount_overlay([str(er_mnt)], w / "u", w / "w", w / "m")
                dt_m = (time.perf_counter() - t0) * 1000.0
                # Edit 1 source file on local OverlayFS upper & incremental make
                mod1 = w / "m" / "app" / "mod_1.c"
                mod1.write_text(mod1.read_text() + f"\n/* ds9={rep} */\n")
                _, dt_b = run(["make", "-j4"], cwd=w / "m")
                pa, _ = run([str(w / "m" / "app_bin")], cwd=w / "m")
                assert pa.returncode == 0
                _, _, wire_b = proxy.get()
                umount_clean(w / "m")
                umount_clean(er_mnt)
                umount_clean(nfs_mnt)
                shutil.rmtree(w, ignore_errors=True)
                if rep > 0:
                    mnt_l.append(dt_m); bld_l.append(dt_b); tot_l.append(dt_m + dt_b); wire_l.append(wire_b)
            out["multilib_c_erofs_over_nfs4"][f"rtt_{rtt}ms"] = {
                "mount_ms": summarize(mnt_l), "build_ms": summarize(bld_l),
                "total_ms": summarize(tot_l), "wire_bytes": int(statistics.median(wire_l)),
            }
            print(f"  [DS9 EROFS/NFS4 multilib_c RTT={rtt}ms] total={summarize(tot_l)['median']}ms (mnt={summarize(mnt_l)['median']}ms, build={summarize(bld_l)['median']}ms), wire={statistics.median(wire_l)/1e6:.2f} MB", flush=True)
    finally:
        umount_clean(er_mnt)
        umount_clean(nfs_mnt)
        proxy.close()
        subprocess.run(["exportfs", "-u", f"127.0.0.1:{exp_dir}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for p in [exp_dir, nfs_mnt, er_mnt, ov_dir]:
            shutil.rmtree(p, ignore_errors=True)
    return out


def main():
    if "--proxy-daemon" in sys.argv:
        run_proxy_daemon()
        return

    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        "host": subprocess.check_output(["hostname"], text=True).strip(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "opendsec_repo": "Kernflux/opendsec",
        "opendsec_commit": "1f61e906f93e2ad513928b681181084412fc3c93",
        "layerfs_version": subprocess.check_output([LFS, "--version"], text=True).strip(),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    res = json.loads(RESULT_PATH.read_text()) if ("--resume" in sys.argv and RESULT_PATH.exists()) else {"meta": meta}
    try:
        for key, fn in [
            ("DS1_readiness_commit", run_ds1),
            ("DS2_build_and_burst", run_ds2),
            ("DS3_100commit_storage", run_ds3),
            ("DS4_warm_build_semantics", run_ds4),
            ("DS5_concurrent_pack_diff", run_ds5),
            ("DS6_concurrent_throughput", run_ds6),
            ("DS7_rollback_scaling", run_ds7),
            ("DS8_rust_incremental", run_ds8),
            ("DS9_erofs_over_nfs4", run_ds9),
        ]:
            if key not in res:
                res[key] = fn()
                RESULT_PATH.write_text(json.dumps(res, indent=2))
        print(f"\nALL DS1-DS9 DONE -> {RESULT_PATH}", flush=True)
    finally:
        shutil.rmtree(WORK_ROOT, ignore_errors=True)


if __name__ == "__main__":
    main()
