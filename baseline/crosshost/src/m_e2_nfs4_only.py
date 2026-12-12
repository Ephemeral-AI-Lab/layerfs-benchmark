#!/usr/bin/env python3
"""
Standalone Part B (Real Linux Kernel NFSv4.2 Shared Warm-Tree Baseline) with separate proxy process
so main process stays strictly single-threaded before any fork()/exec() (eliminates NFS loopback fork deadlock).
Merges into ${HOME}/layerfs_baremetal/results/m_e2_root_btrfs_nfs4.json.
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

NFS_EXPORT_DIR = Path("/tmp/e2_nfs4_export")
NFS_MOUNT_DIR = Path("/tmp/e2_nfs4_mnt")
BASES_DIR = Path("${HOME}/layerfs_baremetal/work/bases")
RESULT_PATH = Path("${HOME}/layerfs_baremetal/results/m_e2_root_btrfs_nfs4.json")
CARGO_BIN = "${HOME}/.cargo/bin"


def run(cmd, cwd=None, env=None, check=True, timeout=180):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(
            f"CMD failed (rc={p.returncode}): {cmd}\nSTDOUT: {p.stdout[-500:]}\nSTDERR: {p.stderr[-500:]}"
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


def run_proxy_daemon():
    """Runs in a dedicated subprocess; communicates via stdin/stdout JSON lines."""
    one_way_s = [0.99 / 2000.0]
    bytes_per_sec = 1000.0 * 1e6 / 8.0
    c2s = [0]
    s2c = [0]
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
        init_line = self.proc.stdout.readline()
        self.port = json.loads(init_line)["port"]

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


def create_rr200_tree(dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    rng = random.Random(200)
    block = bytes(rng.getrandbits(8) for _ in range(4096)) * 128
    for i in range(400):
        sub = dst / f"d_{i // 40:02d}"
        sub.mkdir(exist_ok=True)
        hdr = f"RR200_{i:04d}_".encode()
        (sub / f"f_{i:04d}.bin").write_bytes(hdr + block[len(hdr):])


def read_rr200_fraction(root: Path, pct: int):
    n_files = max(1, int(round(400 * pct / 100.0)))
    t0 = time.perf_counter()
    total_b = 0
    for i in range(n_files):
        data = (root / f"d_{i // 40:02d}" / f"f_{i:04d}.bin").read_bytes()
        total_b += len(data)
    return (time.perf_counter() - t0) * 1000.0, total_b


def edit_multilib_c(root: Path, tag: int):
    src_mod1 = root / "app" / "mod_1.c"
    txt = src_mod1.read_text()
    lines = [l for l in txt.splitlines() if not l.startswith("/* btrfs_nfs_tag=")]
    lines.append(f"/* btrfs_nfs_tag={tag} */")
    src_mod1.write_text("\n".join(lines) + "\n")


def build_and_verify_multilib_c(root: Path):
    t0 = time.perf_counter()
    p, _ = run(["make", "-j4"], cwd=root)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    n_cc = sum(1 for l in (p.stdout + p.stderr).splitlines() if " -c " in l and ".c" in l)
    pa, _ = run([str(root / "app_bin")], cwd=root)
    return dt_ms, n_cc, pa.stdout.strip()


def edit_rust_ws(root: Path, tag: int):
    f = root / "crates" / "mod_1" / "src" / "lib.rs"
    txt = f.read_text()
    lines = [l for l in txt.splitlines() if not l.startswith("// e2_root_tag=")]
    lines.append(f"// e2_root_tag={tag}")
    f.write_text("\n".join(lines) + "\n")


def build_and_verify_rust_ws(root: Path):
    env = os.environ.copy()
    env["RUSTUP_HOME"] = "${HOME}/.rustup"
    env["CARGO_HOME"] = "${HOME}/.cargo"
    env["PATH"] = f"{CARGO_BIN}:{env.get('PATH', '')}"
    t0 = time.perf_counter()
    run(["cargo", "build", "--offline", "--quiet"], cwd=root, env=env)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    pa, _ = run([str(root / "target" / "debug" / "app_cli")], cwd=root, env=env)
    return dt_ms, pa.stdout.strip()


def main():
    if "--proxy-daemon" in sys.argv:
        run_proxy_daemon()
        return

    print("=== Part B: Real Linux Kernel NFSv4.2 Shared Warm-Tree (Dedicated Proxy Process) ===", flush=True)
    subprocess.run(["umount", "-lf", str(NFS_MOUNT_DIR)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if NFS_EXPORT_DIR.exists():
        shutil.rmtree(NFS_EXPORT_DIR, ignore_errors=True)
    NFS_EXPORT_DIR.mkdir(parents=True)
    NFS_MOUNT_DIR.mkdir(parents=True, exist_ok=True)

    shutil.copytree(BASES_DIR / "multilib_c", NFS_EXPORT_DIR / "multilib_c", symlinks=True)
    run(["make", "-j4"], cwd=NFS_EXPORT_DIR / "multilib_c")
    shutil.copytree(BASES_DIR / "rust_ws", NFS_EXPORT_DIR / "rust_ws", symlinks=True)
    create_rr200_tree(NFS_EXPORT_DIR / "rr200")

    run(["exportfs", "-i", "-o", "rw,sync,no_subtree_check,no_root_squash,insecure", f"127.0.0.1:{NFS_EXPORT_DIR}"])
    proxy = ProxyClient()
    out = {}

    def mount_nfs():
        run([
            "mount", "-t", "nfs4",
            "-o", f"vers=4.2,proto=tcp,port={proxy.port},nosharecache,soft,timeo=300",
            f"127.0.0.1:{NFS_EXPORT_DIR}", str(NFS_MOUNT_DIR)
        ])

    def umount_nfs():
        run(["umount", str(NFS_MOUNT_DIR)], check=False)

    try:
        print("  [B1] NFSv4.2 rr200 (2%/10%/30%/70% cold mount @ 0.99 ms RTT)...", flush=True)
        proxy.set_rtt(0.99)
        rr_res = {}
        for pct in [2, 10, 30, 70]:
            mnt_l, read_l, tot_l, wire_l = [], [], [], []
            for rep in range(6):
                proxy.reset()
                t0 = time.perf_counter()
                mount_nfs()
                dt_mnt = (time.perf_counter() - t0) * 1000.0
                dt_read, _ = read_rr200_fraction(NFS_MOUNT_DIR / "rr200", pct)
                _, _, wire_b = proxy.get()
                umount_nfs()
                if rep > 0:
                    mnt_l.append(dt_mnt); read_l.append(dt_read); tot_l.append(dt_mnt + dt_read); wire_l.append(wire_b)
            rr_res[f"read_{pct}pct"] = {
                "mount_ms": summarize(mnt_l), "read_ms": summarize(read_l),
                "total_ms": summarize(tot_l), "wire_bytes": int(statistics.median(wire_l)),
            }
            print(f"    NFSv4.2 rr200 [{pct}%]: total={rr_res[f'read_{pct}pct']['total_ms']['median']}ms "
                  f"(mnt={rr_res[f'read_{pct}pct']['mount_ms']['median']}ms, read={rr_res[f'read_{pct}pct']['read_ms']['median']}ms), "
                  f"wire={rr_res[f'read_{pct}pct']['wire_bytes']/1e6:.2f} MB", flush=True)
        out["rr200_cold_mount_0_99ms"] = rr_res

        print("  [B2] NFSv4.2 multilib_c RTT sweep (0.99, 5, 15, 30 ms)...", flush=True)
        rtt_res = {}
        for rtt in [0.99, 5.0, 15.0, 30.0]:
            proxy.set_rtt(rtt)
            mnt_l, build_l, tot_l, wire_l, ncc_l = [], [], [], [], []
            for rep in range(6):
                edit_multilib_c(NFS_EXPORT_DIR / "multilib_c", int(rtt * 100) + rep)
                proxy.reset()
                t0 = time.perf_counter()
                mount_nfs()
                dt_mnt = (time.perf_counter() - t0) * 1000.0
                dt_build, n_cc, _ = build_and_verify_multilib_c(NFS_MOUNT_DIR / "multilib_c")
                _, _, wire_b = proxy.get()
                umount_nfs()
                if rep > 0:
                    mnt_l.append(dt_mnt); build_l.append(dt_build); tot_l.append(dt_mnt + dt_build)
                    wire_l.append(wire_b); ncc_l.append(n_cc)
            rtt_res[f"rtt_{rtt}ms"] = {
                "mount_ms": summarize(mnt_l), "build_ms": summarize(build_l),
                "total_ms": summarize(tot_l), "wire_bytes": int(statistics.median(wire_l)),
                "recompiled_o_median": int(statistics.median(ncc_l)),
            }
            print(f"    NFSv4.2 multilib_c [RTT={rtt}ms]: total={rtt_res[f'rtt_{rtt}ms']['total_ms']['median']}ms "
                  f"(mnt={rtt_res[f'rtt_{rtt}ms']['mount_ms']['median']}ms, build={rtt_res[f'rtt_{rtt}ms']['build_ms']['median']}ms), "
                  f"wire={rtt_res[f'rtt_{rtt}ms']['wire_bytes']/1024:.1f} KiB, .o={rtt_res[f'rtt_{rtt}ms']['recompiled_o_median']}", flush=True)
        out["multilib_c_rtt_sweep"] = rtt_res

        print("  [B3] NFSv4.2 rust_ws @ 0.99 ms RTT...", flush=True)
        proxy.set_rtt(0.99)
        mnt_l, build_l, tot_l, wire_l = [], [], [], []
        for rep in range(4):
            edit_rust_ws(NFS_EXPORT_DIR / "rust_ws", 500 + rep)
            proxy.reset()
            t0 = time.perf_counter()
            mount_nfs()
            dt_mnt = (time.perf_counter() - t0) * 1000.0
            dt_build, _ = build_and_verify_rust_ws(NFS_MOUNT_DIR / "rust_ws")
            _, _, wire_b = proxy.get()
            umount_nfs()
            if rep > 0:
                mnt_l.append(dt_mnt); build_l.append(dt_build); tot_l.append(dt_mnt + dt_build); wire_l.append(wire_b)
        out["rust_ws_0_99ms"] = {
            "mount_ms": summarize(mnt_l), "build_ms": summarize(build_l),
            "total_ms": summarize(tot_l), "wire_bytes": int(statistics.median(wire_l)),
        }
        print(f"    NFSv4.2 rust_ws [0.99ms]: total={out['rust_ws_0_99ms']['total_ms']['median']}ms "
              f"(mnt={out['rust_ws_0_99ms']['mount_ms']['median']}ms, build={out['rust_ws_0_99ms']['build_ms']['median']}ms), "
              f"wire={out['rust_ws_0_99ms']['wire_bytes']/1e6:.2f} MB", flush=True)

        print("  [B4] NFSv4.2 private branch copy cost (cp -a multilib_c)...", flush=True)
        proxy.set_rtt(0.99)
        mount_nfs()
        cp_l, wire_l = [], []
        for rep in range(6):
            priv = NFS_MOUNT_DIR / f"priv_branch_{rep}"
            if priv.exists():
                shutil.rmtree(priv)
            proxy.reset()
            _, dt_cp = run(["cp", "-a", str(NFS_MOUNT_DIR / "multilib_c"), str(priv)])
            _, _, wire_b = proxy.get()
            shutil.rmtree(priv, ignore_errors=True)
            if rep > 0:
                cp_l.append(dt_cp); wire_l.append(wire_b)
        umount_nfs()
        out["private_branch_cp_a_multilib_c"] = {
            "copy_ms": summarize(cp_l), "wire_bytes": int(statistics.median(wire_l)),
        }
        print(f"    NFSv4.2 private branch cp -a: {out['private_branch_cp_a_multilib_c']['copy_ms']['median']}ms, "
              f"wire={out['private_branch_cp_a_multilib_c']['wire_bytes']/1e6:.2f} MB", flush=True)

    finally:
        umount_nfs()
        proxy.close()
        subprocess.run(["exportfs", "-u", f"127.0.0.1:{NFS_EXPORT_DIR}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(NFS_EXPORT_DIR, ignore_errors=True)
        shutil.rmtree(NFS_MOUNT_DIR, ignore_errors=True)

    existing = json.loads(RESULT_PATH.read_text()) if RESULT_PATH.exists() else {}
    existing["part_b_nfsv42_shared_warm"] = out
    RESULT_PATH.write_text(json.dumps(existing, indent=2))
    print(f"\nMERGED PART B -> {RESULT_PATH}", flush=True)


if __name__ == "__main__":
    main()
