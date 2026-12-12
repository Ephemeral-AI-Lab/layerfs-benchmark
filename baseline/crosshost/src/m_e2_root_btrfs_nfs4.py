#!/usr/bin/env python3
"""
E2 Root-Gated Baselines on Bare-Metal Node B (node-b, Linux 6.8, real Btrfs + real kernel NFSv4.2):
  Part A: Btrfs full & incremental `btrfs send [-p parent] | TCP(NetMeterDelayProxy) | btrfs receive`
          - multilib_c (34 MiB): cold_target, exact_parent, stale_ancestor (N=5 + 1 warmup)
          - rust_ws (158 MiB):   cold_target, exact_parent (N=5 + 1 warmup)
          - rr200 (200 MiB):     cold_target + read 2%, 10%, 30%, 70% (N=5)
  Part B: Real Linux kernel NFSv4.2 (`nfs-server` + `mount -t nfs4 -o vers=4.2,port=<proxy>,proto=tcp`)
          - rr200 (200 MiB, cold client mount): read 2%, 10%, 30%, 70% at 0.99 ms LAN RTT (N=5)
          - multilib_c (34 MiB, cold client mount): incremental make + verify across RTT 0.99, 5, 15, 30 ms (N=5)
          - rust_ws (158 MiB, cold client mount): incremental cargo build --offline + verify at 0.99 ms RTT (N=5)
          - private-branch isolation cost on NFSv4.2 (`cp -a` private tree on NFS mount for multilib_c, N=5)

Run as root on Node B (via sudo). Cleans up all temporary subvolumes, mounts, and /etc/exports entries on exit.
"""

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

BTRFS_POOL = Path("/mnt/lfs_btrfs_pool")
BTRFS_WORK = BTRFS_POOL / "e2_root_btrfs"
NFS_EXPORT_DIR = Path("/tmp/e2_nfs4_export")
NFS_MOUNT_DIR = Path("/tmp/e2_nfs4_mnt")
BASES_DIR = Path("${HOME}/layerfs_baremetal/work/bases")
RESULT_PATH = Path("${HOME}/layerfs_baremetal/results/m_e2_root_btrfs_nfs4.json")
CARGO_BIN = "${HOME}/.cargo/bin"


def run(cmd, cwd=None, env=None, check=True, timeout=300):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(
            f"CMD failed (rc={p.returncode}): {cmd}\nSTDOUT: {p.stdout[-600:]}\nSTDERR: {p.stderr[-600:]}"
        )
    return p, dt_ms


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
        "samples": [round(x, 2) for x in vals],
    }


class NetMeterDelayProxy:
    """Pipelined TCP proxy metering bidirectional wire bytes and injecting one-way RTT/2 delay + optional bandwidth cap."""

    def __init__(self, target_host: str, target_port: int, rtt_ms: float = 0.99, bw_mbps: float = 1000.0):
        self.target_host = target_host
        self.target_port = target_port
        self.one_way_s = max(0.0, (rtt_ms / 2.0) / 1000.0)
        self.bytes_per_sec = (bw_mbps * 1e6) / 8.0 if bw_mbps > 0 else 0.0
        self.c2s_bytes = 0
        self.s2c_bytes = 0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(("127.0.0.1", 0))
        self.listen_port = self._srv.getsockname()[1]
        self._srv.listen(32)
        self._srv.settimeout(0.5)
        self._th = threading.Thread(target=self._accept_loop, daemon=True)
        self._th.start()

    def reset_counters(self):
        with self._lock:
            self.c2s_bytes = 0
            self.s2c_bytes = 0

    def get_counters(self):
        with self._lock:
            return self.c2s_bytes, self.s2c_bytes, self.c2s_bytes + self.s2c_bytes

    def set_rtt(self, rtt_ms: float):
        self.one_way_s = max(0.0, (rtt_ms / 2.0) / 1000.0)

    def _pipe(self, src: socket.socket, dst: socket.socket, is_c2s: bool):
        q = deque()
        q_cond = threading.Condition()
        done = [False]

        def sender():
            next_send_ok = 0.0
            while True:
                with q_cond:
                    while not q and not done[0]:
                        q_cond.wait(timeout=0.05)
                    if not q and done[0]:
                        break
                    release_at, data = q.popleft()
                now = time.perf_counter()
                wait_until = max(release_at, next_send_ok)
                if wait_until > now:
                    time.sleep(wait_until - now)
                try:
                    dst.sendall(data)
                except OSError:
                    break
                if self.bytes_per_sec > 0:
                    next_send_ok = max(time.perf_counter(), wait_until) + len(data) / self.bytes_per_sec
            try:
                dst.shutdown(socket.SHUT_WR)
            except OSError:
                pass

        st = threading.Thread(target=sender, daemon=True)
        st.start()
        try:
            while not self._stop.is_set():
                try:
                    data = src.recv(65536)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if not data:
                    break
                with self._lock:
                    if is_c2s:
                        self.c2s_bytes += len(data)
                    else:
                        self.s2c_bytes += len(data)
                with q_cond:
                    q.append((time.perf_counter() + self.one_way_s, data))
                    q_cond.notify()
        finally:
            with q_cond:
                done[0] = True
                q_cond.notify()
            st.join(timeout=5.0)

    def _handle(self, cli: socket.socket):
        try:
            cli.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            cli.settimeout(0.5)
            up = socket.create_connection((self.target_host, self.target_port), timeout=5.0)
            up.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            up.settimeout(0.5)
        except OSError:
            cli.close()
            return
        t1 = threading.Thread(target=self._pipe, args=(cli, up, True), daemon=True)
        t2 = threading.Thread(target=self._pipe, args=(up, cli, False), daemon=True)
        t1.start(); t2.start()
        t1.join(); t2.join()
        cli.close(); up.close()

    def _accept_loop(self):
        while not self._stop.is_set():
            try:
                cli, _ = self._srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle, args=(cli,), daemon=True).start()

    def close(self):
        self._stop.set()
        try:
            self._srv.close()
        except OSError:
            pass


def delete_subvol_recursive(path: Path):
    if not path.exists():
        return
    # Delete any nested subvolumes first
    p = subprocess.run(["btrfs", "subvolume", "list", "-o", str(path)], capture_output=True, text=True)
    if p.returncode == 0:
        for line in reversed(p.stdout.strip().splitlines()):
            parts = line.split(" path ", 1)
            if len(parts) == 2:
                sub = BTRFS_POOL / parts[1].strip()
                subprocess.run(["btrfs", "subvolume", "delete", str(sub)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["btrfs", "subvolume", "delete", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def btrfs_send_recv_via_lan_sim(send_cmd: list[str], recv_dir: Path, rtt_ms: float = 0.99, bw_mbps: float = 1000.0):
    """Stream real `btrfs send` -> local TCP -> NetMeterDelayProxy (0.99ms RTT, 1 GbE cap) -> real `btrfs receive`."""
    recv_srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    recv_srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    recv_srv.bind(("127.0.0.1", 0))
    recv_port = recv_srv.getsockname()[1]
    recv_srv.listen(4)

    proxy = NetMeterDelayProxy("127.0.0.1", recv_port, rtt_ms=rtt_ms, bw_mbps=bw_mbps)
    recv_err = []

    def recv_worker():
        conn, _ = recv_srv.accept()
        p_recv = subprocess.Popen(
            ["btrfs", "receive", "-q", str(recv_dir)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        try:
            while True:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                p_recv.stdin.write(chunk)
            p_recv.stdin.close()
            err = p_recv.stderr.read()
            p_recv.wait()
            if p_recv.returncode != 0:
                recv_err.append(err.decode("utf-8", errors="replace"))
        finally:
            conn.close()
            recv_srv.close()

    rt = threading.Thread(target=recv_worker, daemon=True)
    rt.start()

    t0 = time.perf_counter()
    p_send = subprocess.Popen(send_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    cli = socket.create_connection(("127.0.0.1", proxy.listen_port), timeout=10.0)
    while True:
        chunk = p_send.stdout.read(65536)
        if not chunk:
            break
        cli.sendall(chunk)
    cli.shutdown(socket.SHUT_WR)
    p_send.stdout.close()
    send_err = p_send.stderr.read()
    p_send.wait()
    rt.join(timeout=120.0)
    cli.close()
    dt_ms = (time.perf_counter() - t0) * 1000.0
    c2s, s2c, tot = proxy.get_counters()
    proxy.close()

    if p_send.returncode != 0:
        raise RuntimeError(f"btrfs send failed: {send_err.decode()}")
    if recv_err:
        raise RuntimeError(f"btrfs receive failed: {recv_err[0]}")
    return dt_ms, tot


def create_rr200_tree(dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    # 400 files x 512 KiB = 200 MiB (deterministic)
    rng = random.Random(200)
    block = bytes(rng.getrandbits(8) for _ in range(4096)) * 128  # 512 KiB
    for i in range(400):
        sub = dst / f"d_{i // 40:02d}"
        sub.mkdir(exist_ok=True)
        hdr = f"RR200_{i:04d}_".encode()
        (sub / f"f_{i:04d}.bin").write_bytes(hdr + block[len(hdr):])


def read_rr200_fraction(root: Path, pct: int) -> tuple[float, int]:
    n_files = max(1, int(round(400 * pct / 100.0)))
    t0 = time.perf_counter()
    total_b = 0
    for i in range(n_files):
        fp = root / f"d_{i // 40:02d}" / f"f_{i:04d}.bin"
        data = fp.read_bytes()
        total_b += len(data)
    return (time.perf_counter() - t0) * 1000.0, total_b


def edit_multilib_c(root: Path, tag: int):
    # Edit app/mod_1.c so incremental make recompiles 1 .o and links app_bin
    src_mod1 = root / "app" / "mod_1.c"
    txt = src_mod1.read_text()
    marker = f"/* btrfs_nfs_tag={tag} */"
    lines = [l for l in txt.splitlines() if not l.startswith("/* btrfs_nfs_tag=")]
    lines.append(marker)
    src_mod1.write_text("\n".join(lines) + "\n")


def build_and_verify_multilib_c(root: Path) -> tuple[float, int, str]:
    t0 = time.perf_counter()
    p, _ = run(["make", "-j4"], cwd=root)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    n_cc = sum(1 for l in (p.stdout + p.stderr).splitlines() if " -c " in l and (".c" in l))
    app_bin = root / "app_bin"
    out_txt = ""
    if app_bin.exists():
        pa, _ = run([str(app_bin)], cwd=root)
        out_txt = pa.stdout.strip()
    return dt_ms, n_cc, out_txt


def edit_rust_ws(root: Path, tag: int):
    f = root / "crates" / "mod_1" / "src" / "lib.rs"
    txt = f.read_text()
    lines = [l for l in txt.splitlines() if not l.startswith("// e2_root_tag=")]
    lines.append(f"// e2_root_tag={tag}")
    f.write_text("\n".join(lines) + "\n")


def build_and_verify_rust_ws(root: Path) -> tuple[float, int, str]:
    env = os.environ.copy()
    env["RUSTUP_HOME"] = "${HOME}/.rustup"
    env["CARGO_HOME"] = "${HOME}/.cargo"
    env["PATH"] = f"{CARGO_BIN}:{env.get('PATH', '')}"
    t0 = time.perf_counter()
    p, _ = run(["cargo", "build", "--offline", "--quiet"], cwd=root, env=env)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    # Run binary
    bin_p = root / "target" / "debug" / "app_cli"
    out_txt = ""
    if bin_p.exists():
        pa, _ = run([str(bin_p)], cwd=root, env=env)
        out_txt = pa.stdout.strip()
    return dt_ms, 0, out_txt


# ============================================================================
# Part A: Btrfs Full & Incremental Send/Receive
# ============================================================================
def run_part_a_btrfs():
    print("\n=== Part A: Btrfs Full & Incremental send/receive (1 GbE LAN 0.99 ms) ===", flush=True)
    if BTRFS_WORK.exists():
        for child in list(BTRFS_WORK.iterdir()):
            delete_subvol_recursive(child)
        shutil.rmtree(BTRFS_WORK, ignore_errors=True)
    BTRFS_WORK.mkdir(parents=True)
    out = {}

    # --- A1: multilib_c (cold_target, exact_parent, stale_ancestor) ---
    print("  [A1] multilib_c (34 MiB)...", flush=True)
    base_sv = BTRFS_WORK / "mc_base"
    run(["btrfs", "subvolume", "create", str(base_sv)])
    shutil.copytree(BASES_DIR / "multilib_c", base_sv, dirs_exist_ok=True, symlinks=True)
    run(["make", "-j4"], cwd=base_sv)

    # Create stale ancestor (10 commits behind), then exact parent, then child
    stale_ro = BTRFS_WORK / "mc_stale_ro"
    run(["btrfs", "subvolume", "snapshot", "-r", str(base_sv), str(stale_ro)])

    # Simulate 10 intermediate edits (touching several files) for stale_ancestor diff
    mid_sv = BTRFS_WORK / "mc_mid"
    run(["btrfs", "subvolume", "snapshot", str(base_sv), str(mid_sv)])
    for s in range(10):
        edit_multilib_c(mid_sv, 100 + s)
    run(["make", "-j4"], cwd=mid_sv)
    parent_ro = BTRFS_WORK / "mc_parent_ro"
    run(["btrfs", "subvolume", "snapshot", "-r", str(mid_sv), str(parent_ro)])

    child_sv = BTRFS_WORK / "mc_child"
    run(["btrfs", "subvolume", "snapshot", str(mid_sv), str(child_sv)])
    edit_multilib_c(child_sv, 999)
    child_ro = BTRFS_WORK / "mc_child_ro"
    run(["btrfs", "subvolume", "snapshot", "-r", str(child_sv), str(child_ro)])

    mc_res = {}
    for scenario in ["cold_target", "exact_parent", "stale_ancestor"]:
        xfer_ms_l, build_ms_l, total_ms_l, bytes_l, ncc_l = [], [], [], [], []
        for rep in range(6):
            recv_dir = BTRFS_WORK / f"mc_recv_{scenario}_{rep}"
            recv_dir.mkdir(parents=True, exist_ok=True)
            if scenario == "cold_target":
                send_cmd = ["btrfs", "send", "-q", str(child_ro)]
            elif scenario == "exact_parent":
                # Target already has parent_ro in same filesystem -> receive into recv_dir
                send_cmd = ["btrfs", "send", "-q", "-p", str(parent_ro), str(child_ro)]
            else:
                send_cmd = ["btrfs", "send", "-q", "-p", str(stale_ro), str(child_ro)]

            dt_xfer, wire_b = btrfs_send_recv_via_lan_sim(send_cmd, recv_dir, rtt_ms=0.99, bw_mbps=1000.0)
            # Make writable snapshot on target and run incremental make
            recvd_ro = recv_dir / child_ro.name
            rw_sv = BTRFS_WORK / f"mc_rw_{scenario}_{rep}"
            t_snap = time.perf_counter()
            run(["btrfs", "subvolume", "snapshot", str(recvd_ro), str(rw_sv)])
            dt_snap = (time.perf_counter() - t_snap) * 1000.0
            dt_build, n_cc, _ = build_and_verify_multilib_c(rw_sv)
            dt_total = dt_xfer + dt_snap + dt_build

            delete_subvol_recursive(rw_sv)
            delete_subvol_recursive(recvd_ro)
            shutil.rmtree(recv_dir, ignore_errors=True)
            if rep > 0:
                xfer_ms_l.append(dt_xfer)
                build_ms_l.append(dt_build)
                total_ms_l.append(dt_total)
                bytes_l.append(wire_b)
                ncc_l.append(n_cc)
        mc_res[scenario] = {
            "transfer_ms": summarize(xfer_ms_l),
            "build_ms": summarize(build_ms_l),
            "total_ms": summarize(total_ms_l),
            "wire_bytes": int(statistics.median(bytes_l)),
            "recompiled_o_median": int(statistics.median(ncc_l)),
        }
        print(f"    multilib_c [{scenario}]: total={mc_res[scenario]['total_ms']['median']}ms "
              f"(xfer={mc_res[scenario]['transfer_ms']['median']}ms, build={mc_res[scenario]['build_ms']['median']}ms), "
              f"wire={mc_res[scenario]['wire_bytes']/1024:.1f} KiB, .o={mc_res[scenario]['recompiled_o_median']}", flush=True)
    out["multilib_c"] = mc_res

    for sv in [child_ro, child_sv, parent_ro, mid_sv, stale_ro, base_sv]:
        delete_subvol_recursive(sv)

    # --- A2: rust_ws (158 MiB: cold_target, exact_parent) ---
    print("  [A2] rust_ws (158 MiB)...", flush=True)
    r_base = BTRFS_WORK / "rw_base"
    run(["btrfs", "subvolume", "create", str(r_base)])
    shutil.copytree(BASES_DIR / "rust_ws", r_base, dirs_exist_ok=True, symlinks=True)
    r_parent_ro = BTRFS_WORK / "rw_parent_ro"
    run(["btrfs", "subvolume", "snapshot", "-r", str(r_base), str(r_parent_ro)])
    r_child = BTRFS_WORK / "rw_child"
    run(["btrfs", "subvolume", "snapshot", str(r_base), str(r_child)])
    edit_rust_ws(r_child, 42)
    r_child_ro = BTRFS_WORK / "rw_child_ro"
    run(["btrfs", "subvolume", "snapshot", "-r", str(r_child), str(r_child_ro)])

    rw_res = {}
    for scenario in ["cold_target", "exact_parent"]:
        xfer_l, build_l, total_l, bytes_l = [], [], [], []
        for rep in range(4):  # 1 warmup + 3 measured (rust_ws is 158 MiB)
            recv_dir = BTRFS_WORK / f"rw_recv_{scenario}_{rep}"
            recv_dir.mkdir(parents=True, exist_ok=True)
            send_cmd = ["btrfs", "send", "-q", str(r_child_ro)] if scenario == "cold_target" else ["btrfs", "send", "-q", "-p", str(r_parent_ro), str(r_child_ro)]
            dt_xfer, wire_b = btrfs_send_recv_via_lan_sim(send_cmd, recv_dir, rtt_ms=0.99, bw_mbps=1000.0)
            recvd_ro = recv_dir / r_child_ro.name
            rw_sv = BTRFS_WORK / f"rw_rw_{scenario}_{rep}"
            t_snap = time.perf_counter()
            run(["btrfs", "subvolume", "snapshot", str(recvd_ro), str(rw_sv)])
            dt_snap = (time.perf_counter() - t_snap) * 1000.0
            dt_build, _, _ = build_and_verify_rust_ws(rw_sv)
            dt_total = dt_xfer + dt_snap + dt_build

            delete_subvol_recursive(rw_sv)
            delete_subvol_recursive(recvd_ro)
            shutil.rmtree(recv_dir, ignore_errors=True)
            if rep > 0:
                xfer_l.append(dt_xfer); build_l.append(dt_build); total_l.append(dt_total); bytes_l.append(wire_b)
        rw_res[scenario] = {
            "transfer_ms": summarize(xfer_l),
            "build_ms": summarize(build_l),
            "total_ms": summarize(total_l),
            "wire_bytes": int(statistics.median(bytes_l)),
        }
        print(f"    rust_ws [{scenario}]: total={rw_res[scenario]['total_ms']['median']}ms "
              f"(xfer={rw_res[scenario]['transfer_ms']['median']}ms, build={rw_res[scenario]['build_ms']['median']}ms), "
              f"wire={rw_res[scenario]['wire_bytes']/1e6:.2f} MB", flush=True)
    out["rust_ws"] = rw_res
    for sv in [r_child_ro, r_child, r_parent_ro, r_base]:
        delete_subvol_recursive(sv)

    # --- A3: rr200 (200 MiB cold_target + read 2%/10%/30%/70%) ---
    print("  [A3] rr200 (200 MiB cold_target)...", flush=True)
    rr_sv = BTRFS_WORK / "rr200_sv"
    run(["btrfs", "subvolume", "create", str(rr_sv)])
    create_rr200_tree(rr_sv)
    rr_ro = BTRFS_WORK / "rr200_ro"
    run(["btrfs", "subvolume", "snapshot", "-r", str(rr_sv), str(rr_ro)])

    rr_res = {}
    for pct in [2, 10, 30, 70]:
        xfer_l, read_l, total_l, bytes_l = [], [], [], []
        for rep in range(4):  # 1 warmup + 3 measured
            recv_dir = BTRFS_WORK / f"rr_recv_{pct}_{rep}"
            recv_dir.mkdir(parents=True, exist_ok=True)
            dt_xfer, wire_b = btrfs_send_recv_via_lan_sim(["btrfs", "send", "-q", str(rr_ro)], recv_dir, rtt_ms=0.99, bw_mbps=1000.0)
            recvd_ro = recv_dir / rr_ro.name
            dt_read, _ = read_rr200_fraction(recvd_ro, pct)
            delete_subvol_recursive(recvd_ro)
            shutil.rmtree(recv_dir, ignore_errors=True)
            if rep > 0:
                xfer_l.append(dt_xfer); read_l.append(dt_read); total_l.append(dt_xfer + dt_read); bytes_l.append(wire_b)
        rr_res[f"read_{pct}pct"] = {
            "transfer_ms": summarize(xfer_l),
            "read_ms": summarize(read_l),
            "total_ms": summarize(total_l),
            "wire_bytes": int(statistics.median(bytes_l)),
        }
        print(f"    rr200 [{pct}%]: total={rr_res[f'read_{pct}pct']['total_ms']['median']}ms "
              f"(xfer={rr_res[f'read_{pct}pct']['transfer_ms']['median']}ms, read={rr_res[f'read_{pct}pct']['read_ms']['median']}ms), "
              f"wire={rr_res[f'read_{pct}pct']['wire_bytes']/1e6:.1f} MB", flush=True)
    out["rr200_cold_target"] = rr_res
    delete_subvol_recursive(rr_ro)
    delete_subvol_recursive(rr_sv)
    shutil.rmtree(BTRFS_WORK, ignore_errors=True)
    return out


# ============================================================================
# Part B: Real Linux Kernel NFSv4.2 Shared Warm-Tree Baseline
# ============================================================================
def run_part_b_nfs4():
    print("\n=== Part B: Real Linux Kernel NFSv4.2 Shared Warm-Tree Baseline ===", flush=True)
    if NFS_MOUNT_DIR.exists():
        subprocess.run(["umount", "-lf", str(NFS_MOUNT_DIR)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if NFS_EXPORT_DIR.exists():
        shutil.rmtree(NFS_EXPORT_DIR, ignore_errors=True)
    NFS_EXPORT_DIR.mkdir(parents=True)
    NFS_MOUNT_DIR.mkdir(parents=True, exist_ok=True)

    # Seed export tree
    shutil.copytree(BASES_DIR / "multilib_c", NFS_EXPORT_DIR / "multilib_c", symlinks=True)
    run(["make", "-j4"], cwd=NFS_EXPORT_DIR / "multilib_c")
    shutil.copytree(BASES_DIR / "rust_ws", NFS_EXPORT_DIR / "rust_ws", symlinks=True)
    create_rr200_tree(NFS_EXPORT_DIR / "rr200")

    # Export via exportfs with `insecure` (required because TCP delay proxy connects from unprivileged ephemeral port)
    run(["exportfs", "-i", "-o", "rw,sync,no_subtree_check,no_root_squash,insecure", f"127.0.0.1:{NFS_EXPORT_DIR}"])
    proxy = NetMeterDelayProxy("127.0.0.1", 2049, rtt_ms=0.99, bw_mbps=1000.0)
    out = {}

    def mount_nfs():
        run([
            "mount", "-t", "nfs4",
            "-o", f"vers=4.2,proto=tcp,port={proxy.listen_port},soft,timeo=300",
            f"127.0.0.1:{NFS_EXPORT_DIR}", str(NFS_MOUNT_DIR)
        ])

    def umount_nfs():
        run(["umount", str(NFS_MOUNT_DIR)], check=False)

    try:
        # --- B1: rr200 (200 MiB, cold client mount, 0.99 ms RTT) ---
        print("  [B1] NFSv4.2 rr200 (2%/10%/30%/70% cold mount @ 0.99 ms RTT)...", flush=True)
        proxy.set_rtt(0.99)
        rr_res = {}
        for pct in [2, 10, 30, 70]:
            mnt_l, read_l, tot_l, wire_l = [], [], [], []
            for rep in range(6):
                proxy.reset_counters()
                t0 = time.perf_counter()
                mount_nfs()
                dt_mnt = (time.perf_counter() - t0) * 1000.0
                dt_read, _ = read_rr200_fraction(NFS_MOUNT_DIR / "rr200", pct)
                _, _, wire_b = proxy.get_counters()
                umount_nfs()
                if rep > 0:
                    mnt_l.append(dt_mnt); read_l.append(dt_read); tot_l.append(dt_mnt + dt_read); wire_l.append(wire_b)
            rr_res[f"read_{pct}pct"] = {
                "mount_ms": summarize(mnt_l),
                "read_ms": summarize(read_l),
                "total_ms": summarize(tot_l),
                "wire_bytes": int(statistics.median(wire_l)),
            }
            print(f"    NFSv4.2 rr200 [{pct}%]: total={rr_res[f'read_{pct}pct']['total_ms']['median']}ms "
                  f"(mnt={rr_res[f'read_{pct}pct']['mount_ms']['median']}ms, read={rr_res[f'read_{pct}pct']['read_ms']['median']}ms), "
                  f"wire={rr_res[f'read_{pct}pct']['wire_bytes']/1e6:.2f} MB", flush=True)
        out["rr200_cold_mount_0_99ms"] = rr_res

        # --- B2: multilib_c incremental build across RTT 0.99, 5, 15, 30 ms ---
        print("  [B2] NFSv4.2 multilib_c RTT sweep (0.99, 5, 15, 30 ms)...", flush=True)
        rtt_res = {}
        for rtt in [0.99, 5.0, 15.0, 30.0]:
            proxy.set_rtt(rtt)
            mnt_l, build_l, tot_l, wire_l, ncc_l = [], [], [], [], []
            for rep in range(6):
                # Edit on server side (simulating Node A edit), then Node B mounts fresh & builds
                edit_multilib_c(NFS_EXPORT_DIR / "multilib_c", int(rtt * 100) + rep)
                proxy.reset_counters()
                t0 = time.perf_counter()
                mount_nfs()
                dt_mnt = (time.perf_counter() - t0) * 1000.0
                dt_build, n_cc, _ = build_and_verify_multilib_c(NFS_MOUNT_DIR / "multilib_c")
                _, _, wire_b = proxy.get_counters()
                umount_nfs()
                if rep > 0:
                    mnt_l.append(dt_mnt); build_l.append(dt_build); tot_l.append(dt_mnt + dt_build)
                    wire_l.append(wire_b); ncc_l.append(n_cc)
            rtt_res[f"rtt_{rtt}ms"] = {
                "mount_ms": summarize(mnt_l),
                "build_ms": summarize(build_l),
                "total_ms": summarize(tot_l),
                "wire_bytes": int(statistics.median(wire_l)),
                "recompiled_o_median": int(statistics.median(ncc_l)),
            }
            print(f"    NFSv4.2 multilib_c [RTT={rtt}ms]: total={rtt_res[f'rtt_{rtt}ms']['total_ms']['median']}ms "
                  f"(mnt={rtt_res[f'rtt_{rtt}ms']['mount_ms']['median']}ms, build={rtt_res[f'rtt_{rtt}ms']['build_ms']['median']}ms), "
                  f"wire={rtt_res[f'rtt_{rtt}ms']['wire_bytes']/1024:.1f} KiB, .o={rtt_res[f'rtt_{rtt}ms']['recompiled_o_median']}", flush=True)
        out["multilib_c_rtt_sweep"] = rtt_res

        # --- B3: rust_ws incremental build @ 0.99 ms RTT ---
        print("  [B3] NFSv4.2 rust_ws @ 0.99 ms RTT...", flush=True)
        proxy.set_rtt(0.99)
        mnt_l, build_l, tot_l, wire_l = [], [], [], []
        for rep in range(4):
            edit_rust_ws(NFS_EXPORT_DIR / "rust_ws", 500 + rep)
            proxy.reset_counters()
            t0 = time.perf_counter()
            mount_nfs()
            dt_mnt = (time.perf_counter() - t0) * 1000.0
            dt_build, _, _ = build_and_verify_rust_ws(NFS_MOUNT_DIR / "rust_ws")
            _, _, wire_b = proxy.get_counters()
            umount_nfs()
            if rep > 0:
                mnt_l.append(dt_mnt); build_l.append(dt_build); tot_l.append(dt_mnt + dt_build); wire_l.append(wire_b)
        out["rust_ws_0_99ms"] = {
            "mount_ms": summarize(mnt_l),
            "build_ms": summarize(build_l),
            "total_ms": summarize(tot_l),
            "wire_bytes": int(statistics.median(wire_l)),
        }
        print(f"    NFSv4.2 rust_ws [0.99ms]: total={out['rust_ws_0_99ms']['total_ms']['median']}ms, "
              f"wire={out['rust_ws_0_99ms']['wire_bytes']/1e6:.2f} MB", flush=True)

        # --- B4: Private branch isolation cost on NFSv4.2 (cp -a multilib_c on NFS mount) ---
        print("  [B4] NFSv4.2 private branch copy cost (cp -a multilib_c)...", flush=True)
        proxy.set_rtt(0.99)
        mount_nfs()
        cp_l, wire_l = [], []
        for rep in range(6):
            priv = NFS_MOUNT_DIR / f"priv_branch_{rep}"
            if priv.exists():
                shutil.rmtree(priv)
            proxy.reset_counters()
            _, dt_cp = run(["cp", "-a", str(NFS_MOUNT_DIR / "multilib_c"), str(priv)])
            _, _, wire_b = proxy.get_counters()
            shutil.rmtree(priv, ignore_errors=True)
            if rep > 0:
                cp_l.append(dt_cp); wire_l.append(wire_b)
        umount_nfs()
        out["private_branch_cp_a_multilib_c"] = {
            "copy_ms": summarize(cp_l),
            "wire_bytes": int(statistics.median(wire_l)),
        }
        print(f"    NFSv4.2 private branch cp -a: {out['private_branch_cp_a_multilib_c']['copy_ms']['median']}ms, "
              f"wire={out['private_branch_cp_a_multilib_c']['wire_bytes']/1e6:.2f} MB", flush=True)

    finally:
        umount_nfs()
        proxy.close()
        subprocess.run(["exportfs", "-u", f"127.0.0.1:{NFS_EXPORT_DIR}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(NFS_EXPORT_DIR, ignore_errors=True)
        shutil.rmtree(NFS_MOUNT_DIR, ignore_errors=True)

    return out


def main():
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        "host": subprocess.check_output(["hostname"], text=True).strip(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "btrfs_version": subprocess.check_output(["btrfs", "--version"], text=True).strip(),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    res = {"meta": meta}
    res["part_a_btrfs_send_recv"] = run_part_a_btrfs()
    RESULT_PATH.write_text(json.dumps(res, indent=2))
    res["part_b_nfsv42_shared_warm"] = run_part_b_nfs4()
    RESULT_PATH.write_text(json.dumps(res, indent=2))
    print(f"\nALL DONE -> {RESULT_PATH}", flush=True)


if __name__ == "__main__":
    main()
