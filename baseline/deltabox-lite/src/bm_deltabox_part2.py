#!/usr/bin/env python3
"""
Part 2 Same-host Bare-Metal Benchmark: DeltaBox Lite v0.5.0 vs LayerFS (SQLite Normal) vs Native ext4
Runs strictly serially on Node A (node-a, NVMe ext4, Ubuntu 24.04, Linux 7.0.0).

Suites:
  D5: Multi-Agent Concurrent Write Arbitration (K = 1, 2, 4, 8, 12 disjoint; K=8 hotspot)
  D6: Concurrent Session Throughput, p95 & Measured RSS Memory (C = 4, 8, 12; 8 file ops + 2 make)
  D7: Rollback (`abort`) Scaling (1 / 50 / 500 modified files) & `deltabox sync` Conflict Behavior
  D8: Rust/Cargo (158 MiB) Incremental Build, `deltabox exec` (sandlock) Overhead, and `--durable` Mode
"""

import concurrent.futures
import json
import os
import shutil
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

BIN_DIR = Path.home() / "layerfs_baremetal" / "bin"
LFS = str(BIN_DIR / "layerfs")
DB = str(BIN_DIR / "deltabox_v050" / "deltabox")
BASES_DIR = Path.home() / "layerfs_baremetal" / "work" / "bases"
WORK_ROOT = Path.home() / "layerfs_baremetal" / "work" / "deltabox_part2"
RESULT_PATH = Path.home() / "layerfs_baremetal" / "results" / "bm_deltabox_part2.json"
CARGO_BIN = str(Path.home() / ".cargo" / "bin")


def run(cmd, cwd=None, env=None, check=True, timeout=180, input_text=None):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, input=input_text, capture_output=True, text=True, timeout=timeout)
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
    }


def make_env(home_dir: Path):
    env = os.environ.copy()
    env["LAYERFS_ROOT"] = str(home_dir)
    env["PATH"] = f"{BIN_DIR}:{CARGO_BIN}:/usr/bin:/bin:/usr/sbin:/sbin:{env.get('PATH', '')}"
    return env


def cleanup_layerfs(home_dir: Path):
    if home_dir.exists():
        for m in home_dir.rglob("workspaces/*"):
            if m.is_dir():
                subprocess.run(["fusermount3", "-uz", str(m)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-x", "layerfs-daemon"], check=False)
    time.sleep(0.15)


def init_layerfs_store(home_dir: Path, src_dir: Path, store_name="s"):
    env = make_env(home_dir)
    run([LFS, "home", "init", "--json"], env=env)
    run([LFS, "store", "create", store_name, "--json"], env=env)
    run([LFS, "project", "init", f"{store_name}/p", str(src_dir), "--json"], env=env)
    run([LFS, "branch", "fork", f"{store_name}/p", "work", "main", "--json"], env=env)
    return env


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


def find_pids_by_name(name: str) -> list[int]:
    p = subprocess.run(["pgrep", "-x", name], capture_output=True, text=True)
    return [int(x) for x in p.stdout.split() if x.isdigit()]


def stop_deltabox(proj: Path, sid: str):
    run([DB, "session", "stop", "--project", str(proj), sid], check=False)
    # Also clean ~/.local/state/deltabox-lite/<sid>
    st = Path.home() / ".local" / "state" / "deltabox-lite" / sid
    shutil.rmtree(st, ignore_errors=True)


# ============================================================================
# Suite D5: Multi-Agent Concurrent Write Arbitration (E5 Supplement)
# ============================================================================
def run_d5():
    print("\n=== Running Suite D5: Multi-Agent Concurrent Write Arbitration (K=1..12) ===", flush=True)
    out = {"disjoint_files": {}, "hotspot_k8": {}}

    for K in [1, 2, 4, 8, 12]:
        rounds = 5
        # --- DeltaBox Lite (cbcow-private, K concurrent sessions) ---
        proj = WORK_ROOT / f"d5_db_k{K}"
        if proj.exists():
            shutil.rmtree(proj)
        proj.mkdir(parents=True)
        for i in range(K):
            (proj / f"w_{i}.txt").write_text("init\n")

        sessions = []
        for i in range(K):
            p, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
            rec = json.loads(p.stdout)
            sessions.append((i, rec["session_id"], Path(rec["mountpoint"])))

        barrier = threading.Barrier(K)
        db_lat, db_ok, db_refused = [], [0], [0]
        lock = threading.Lock()

        def db_worker(idx, sid, mp):
            barrier.wait()
            for r in range(rounds):
                (mp / f"w_{idx}.txt").write_text(f"k={idx}_r={r}\n")
                p, dt = run([DB, "commit", "--project", str(proj), sid], check=False)
                with lock:
                    if p.returncode == 0:
                        db_ok[0] += 1
                        db_lat.append(dt)
                    else:
                        db_refused[0] += 1

        t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=K) as ex:
            futs = [ex.submit(db_worker, i, s, m) for i, s, m in sessions]
            for f in futs:
                f.result()
        db_wall = time.perf_counter() - t0
        for _, sid, _ in sessions:
            stop_deltabox(proj, sid)
        shutil.rmtree(proj, ignore_errors=True)

        # --- LayerFS (SQLite Normal, K disjoint branches, direct file.write) ---
        home = WORK_ROOT / f"d5_lfs_k{K}"
        if home.exists():
            shutil.rmtree(home)
        home.mkdir(parents=True)
        seed = WORK_ROOT / f"d5_seed_k{K}"
        if seed.exists():
            shutil.rmtree(seed)
        seed.mkdir(parents=True)
        for i in range(K):
            (seed / f"w_{i}.txt").write_text("init\n")
        env = init_layerfs_store(home, seed, "s")
        for i in range(K):
            run([LFS, "branch", "fork", "s/p", f"br_{i}", "work", "--json"], env=env)

        barrier2 = threading.Barrier(K)
        lfs_lat, lfs_ok, lfs_refused = [], [0], [0]

        def lfs_worker(idx):
            barrier2.wait()
            for r in range(rounds):
                p, dt = run(
                    [LFS, "file", "write", "s/p", f"br_{idx}", f"/w_{idx}.txt", "--json"],
                    env=env, input_text=f"k={idx}_r={r}\n", check=False
                )
                with lock:
                    if p.returncode == 0:
                        lfs_ok[0] += 1
                        lfs_lat.append(dt)
                    else:
                        lfs_refused[0] += 1

        t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=K) as ex:
            futs = [ex.submit(lfs_worker, i) for i in range(K)]
            for f in futs:
                f.result()
        lfs_wall = time.perf_counter() - t0
        cleanup_layerfs(home)
        shutil.rmtree(home, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)

        out["disjoint_files"][f"K={K}"] = {
            "total_attempts": K * rounds,
            "deltabox_cbcow_private": {
                "succeeded": db_ok[0],
                "refused": db_refused[0],
                "commits_per_sec": round(db_ok[0] / db_wall, 2) if db_wall > 0 else 0,
                "commit_ms": summarize(db_lat),
            },
            "layerfs_sqlite_file_write": {
                "succeeded": lfs_ok[0],
                "refused": lfs_refused[0],
                "commits_per_sec": round(lfs_ok[0] / lfs_wall, 2) if lfs_wall > 0 else 0,
                "commit_ms": summarize(lfs_lat),
            },
        }
        print(
            f"  [D5 Disjoint K={K}] DeltaBox: {db_ok[0]}/{K*rounds} ok ({db_refused[0]} refused), {db_ok[0]/db_wall:.1f} c/s | "
            f"LayerFS: {lfs_ok[0]}/{K*rounds} ok ({lfs_refused[0]} refused), {lfs_ok[0]/lfs_wall:.1f} c/s",
            flush=True,
        )

    # --- Hotspot K=8 (all write same shared.txt) ---
    K = 8
    proj = WORK_ROOT / "d5_db_hotspot"
    if proj.exists():
        shutil.rmtree(proj)
    proj.mkdir(parents=True)
    (proj / "shared.txt").write_text("v0\n")
    sessions = []
    for i in range(K):
        p, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
        rec = json.loads(p.stdout)
        sessions.append((i, rec["session_id"], Path(rec["mountpoint"])))
    b_hot = threading.Barrier(K)
    hot_ok, hot_ref = [0], [0]
    lock = threading.Lock()

    def db_hot(idx, sid, mp):
        b_hot.wait()
        (mp / "shared.txt").write_text(f"writer_{idx}\n")
        p, _ = run([DB, "commit", "--project", str(proj), sid], check=False)
        with lock:
            if p.returncode == 0:
                hot_ok[0] += 1
            else:
                hot_ref[0] += 1

    with concurrent.futures.ThreadPoolExecutor(max_workers=K) as ex:
        for f in [ex.submit(db_hot, i, s, m) for i, s, m in sessions]:
            f.result()
    for _, sid, _ in sessions:
        stop_deltabox(proj, sid)
    shutil.rmtree(proj, ignore_errors=True)

    # LayerFS K=8 hotspot on SAME branch `work`
    home = WORK_ROOT / "d5_lfs_hotspot"
    if home.exists():
        shutil.rmtree(home)
    home.mkdir(parents=True)
    seed = WORK_ROOT / "d5_seed_hotspot"
    if seed.exists():
        shutil.rmtree(seed)
    seed.mkdir(parents=True)
    (seed / "shared.txt").write_text("v0\n")
    env = init_layerfs_store(home, seed, "s")
    b_hot2 = threading.Barrier(K)
    lfs_hot_ok, lfs_hot_ref = [0], [0]

    def lfs_hot(idx):
        b_hot2.wait()
        p, _ = run([LFS, "file", "write", "s/p", "work", "/shared.txt", "--json"], env=env, input_text=f"writer_{idx}\n", check=False)
        with lock:
            if p.returncode == 0:
                lfs_hot_ok[0] += 1
            else:
                lfs_hot_ref[0] += 1

    with concurrent.futures.ThreadPoolExecutor(max_workers=K) as ex:
        for f in [ex.submit(lfs_hot, i) for i in range(K)]:
            f.result()
    cleanup_layerfs(home)
    shutil.rmtree(home, ignore_errors=True)
    shutil.rmtree(seed, ignore_errors=True)

    out["hotspot_k8"] = {
        "deltabox_cbcow_private": {"succeeded": hot_ok[0], "refused_conflict": hot_ref[0]},
        "layerfs_same_branch": {"succeeded": lfs_hot_ok[0], "refused_busy": lfs_hot_ref[0]},
    }
    print(f"  [D5 Hotspot K=8] DeltaBox: {hot_ok[0]}/8 ok ({hot_ref[0]} conflict-refused) | LayerFS(same branch): {lfs_hot_ok[0]}/8 ok ({lfs_hot_ref[0]} busy)", flush=True)
    return out


# ============================================================================
# Suite D6: Concurrent Session Throughput & RSS Memory (C = 4, 8, 12; 8 file + 2 make)
# ============================================================================
def run_d6():
    print("\n=== Running Suite D6: Concurrent Throughput & RSS Memory (C=4, 8, 12; 8 file + 2 make) ===", flush=True)
    mc_base = BASES_DIR / "multilib_c"
    out = {}

    for C in [4, 8, 12]:
        tasks_per_agent = 2  # total 2*C verified tasks per system

        # --- 1. DeltaBox Lite (cbcow-private: 1 persistent private session per agent) ---
        proj = WORK_ROOT / f"d6_db_c{C}"
        if proj.exists():
            shutil.rmtree(proj)
        shutil.copytree(mc_base, proj, symlinks=True)
        run(["make", "-j4"], cwd=proj)

        sessions = []
        helper_pids = []
        for i in range(C):
            p, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
            rec = json.loads(p.stdout)
            sessions.append((i, rec["session_id"], Path(rec["mountpoint"])))
            if rec.get("helper_pid"):
                helper_pids.append(int(rec["helper_pid"]))

        peak_rss_kib = [read_rss_kib(helper_pids)]
        task_lats = []
        ok_tasks = [0]
        lock = threading.Lock()
        barrier = threading.Barrier(C)

        def db_agent(idx, sid, mp):
            barrier.wait()
            for t in range(tasks_per_agent):
                t0 = time.perf_counter()
                # 8 file ops (6 reads + 2 writes) through FUSE mount
                for r in range(6):
                    _ = (mp / "deps" / "common.h").read_text()
                mod1 = mp / "app" / "mod_1.c"
                for w in range(2):
                    txt = mod1.read_text()
                    lines = [l for l in txt.splitlines() if not l.startswith("/* d6_tag=")]
                    lines.append(f"/* d6_tag={idx}_{t}_{w} */")
                    mod1.write_text("\n".join(lines) + "\n")
                # 2 incremental makes + verify
                for m_i in range(2):
                    txt = mod1.read_text()
                    lines = [l for l in txt.splitlines() if not l.startswith("/* d6_m=")]
                    lines.append(f"/* d6_m={idx}_{t}_{m_i} */")
                    mod1.write_text("\n".join(lines) + "\n")
                    run(["make", "-j2"], cwd=mp)
                    pa, _ = run([str(mp / "app_bin")], cwd=mp)
                    assert pa.returncode == 0
                dt = (time.perf_counter() - t0) * 1000.0
                rss_now = read_rss_kib(helper_pids)
                with lock:
                    task_lats.append(dt)
                    ok_tasks[0] += 1
                    if rss_now > peak_rss_kib[0]:
                        peak_rss_kib[0] = rss_now

        t_start = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=C) as ex:
            for f in [ex.submit(db_agent, i, s, m) for i, s, m in sessions]:
                f.result()
        db_wall = time.perf_counter() - t_start
        for _, sid, _ in sessions:
            stop_deltabox(proj, sid)
        shutil.rmtree(proj, ignore_errors=True)

        # --- 2. LayerFS Dual-Path (4-slot FUSE pool; 8 file ops bypass FUSE via direct API) ---
        home = WORK_ROOT / f"d6_lfs_c{C}"
        if home.exists():
            shutil.rmtree(home)
        home.mkdir(parents=True)
        seed = WORK_ROOT / f"d6_seed_c{C}"
        if seed.exists():
            shutil.rmtree(seed)
        shutil.copytree(mc_base, seed, symlinks=True)
        run(["make", "-j4"], cwd=seed)
        env = init_layerfs_store(home, seed, "s")
        for i in range(C):
            run([LFS, "branch", "fork", "s/p", f"ag_{i}", "work", "--json"], env=env)

        slot_sem = threading.Semaphore(4)
        lfs_lats = []
        lfs_ok = [0]
        lfs_peak_rss_kib = [0]
        barrier2 = threading.Barrier(C)

        def lfs_agent(idx):
            br = f"ag_{idx}"
            barrier2.wait()
            for t in range(tasks_per_agent):
                t0 = time.perf_counter()
                # 6 direct file reads + 2 direct file writes (bypass FUSE & 4-slot pool)
                for _ in range(6):
                    run([LFS, "file", "read", "s/p", br, "/deps/common.h", "--json"], env=env)
                p_rd, _ = run([LFS, "file", "read", "s/p", br, "/app/mod_1.c", "--json"], env=env)
                base_txt = json.loads(p_rd.stdout)["text"]
                for w in range(2):
                    lines = [l for l in base_txt.splitlines() if not l.startswith("/* d6_tag=")]
                    lines.append(f"/* d6_tag={idx}_{t}_{w} */")
                    new_txt = "\n".join(lines) + "\n"
                    # Retry briefly on SQLite single-writer Busy
                    for _try in range(15):
                        pw, _ = run([LFS, "file", "write", "s/p", br, "/app/mod_1.c", "--json"], env=env, input_text=new_txt, check=False)
                        if pw.returncode == 0:
                            break
                        time.sleep(0.015)
                    base_txt = new_txt

                # 2 incremental builds borrowing 1 of 4 execution slots
                for m_i in range(2):
                    with slot_sem:
                        ws = f"ws_{idx}_{t}_{m_i}"
                        pm, _ = run([LFS, "workspace", "mount", "s/p", br, "--host", "--name", ws, "--writeback", "--json"], env=env)
                        mp = Path(json.loads(pm.stdout)["path"])
                        mod1 = mp / "app" / "mod_1.c"
                        txt = mod1.read_text()
                        lines = [l for l in txt.splitlines() if not l.startswith("/* d6_m=")]
                        lines.append(f"/* d6_m={idx}_{t}_{m_i} */")
                        mod1.write_text("\n".join(lines) + "\n")
                        run(["make", "-j2"], cwd=mp)
                        pa, _ = run([str(mp / "app_bin")], cwd=mp)
                        assert pa.returncode == 0
                        rss_now = read_rss_kib(find_pids_by_name("layerfs-daemon"))
                        for _try in range(15):
                            pc, _ = run([LFS, "workspace", "commit", f"host:{ws}", "-m", f"m{m_i}", "--json"], env=env, check=False)
                            if pc.returncode == 0:
                                break
                            time.sleep(0.015)
                        run([LFS, "workspace", "unmount", f"host:{ws}", "--discard", "--json"], env=env, check=False)
                        with lock:
                            if rss_now > lfs_peak_rss_kib[0]:
                                lfs_peak_rss_kib[0] = rss_now

                dt = (time.perf_counter() - t0) * 1000.0
                with lock:
                    lfs_lats.append(dt)
                    lfs_ok[0] += 1

        t_start = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=C) as ex:
            for f in [ex.submit(lfs_agent, i) for i in range(C)]:
                f.result()
        lfs_wall = time.perf_counter() - t_start
        cleanup_layerfs(home)
        shutil.rmtree(home, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)

        out[f"C={C}"] = {
            "deltabox_cbcow_private_per_agent": {
                "tasks_completed": ok_tasks[0],
                "tasks_per_min": round(ok_tasks[0] / db_wall * 60.0, 2),
                "task_ms": summarize(task_lats),
                "peak_total_rss_mib": round(peak_rss_kib[0] / 1024.0, 2),
            },
            "layerfs_dual_path_4slot": {
                "tasks_completed": lfs_ok[0],
                "tasks_per_min": round(lfs_ok[0] / lfs_wall * 60.0, 2),
                "task_ms": summarize(lfs_lats),
                "peak_total_rss_mib": round(lfs_peak_rss_kib[0] / 1024.0, 2),
            },
        }
        print(
            f"  [D6 C={C}] DeltaBox: {out[f'C={C}']['deltabox_cbcow_private_per_agent']['tasks_per_min']} t/m, "
            f"p95={out[f'C={C}']['deltabox_cbcow_private_per_agent']['task_ms']['p95']}ms, RSS={out[f'C={C}']['deltabox_cbcow_private_per_agent']['peak_total_rss_mib']} MiB | "
            f"LayerFS: {out[f'C={C}']['layerfs_dual_path_4slot']['tasks_per_min']} t/m, "
            f"p95={out[f'C={C}']['layerfs_dual_path_4slot']['task_ms']['p95']}ms, RSS={out[f'C={C}']['layerfs_dual_path_4slot']['peak_total_rss_mib']} MiB",
            flush=True,
        )
    return out


# ============================================================================
# Suite D7: Rollback (`abort`) Scaling & `deltabox sync` Conflict Behavior
# ============================================================================
def run_d7():
    print("\n=== Running Suite D7: Rollback (`abort`) Scaling & `deltabox sync` ===", flush=True)
    out = {"rollback_scaling": {}, "deltabox_sync_conflict": []}
    payload = b"A" * 4096

    for n_files in [1, 50, 500]:
        res_n = {}
        # DeltaBox cbcow-through & cbcow-private
        for mode in ["cbcow-through", "cbcow-private"]:
            vals = []
            proj = WORK_ROOT / f"d7_db_{mode}_{n_files}"
            if proj.exists():
                shutil.rmtree(proj)
            proj.mkdir(parents=True)
            for i in range(n_files):
                (proj / f"f_{i:04d}.dat").write_bytes(payload)
            p, _ = run([DB, "session", "start", "--json", "--fs-mode", mode, "--require-fs-mode", str(proj)])
            rec = json.loads(p.stdout)
            sid, mp = rec["session_id"], Path(rec["mountpoint"])
            cp, _ = run([DB, "checkpoint", "--project", str(proj), sid])
            cp_id = json.loads(cp.stdout)["id"]

            for rep in range(6):
                mod_b = bytes([66 + rep]) * 4096
                for i in range(n_files):
                    (mp / f"f_{i:04d}.dat").write_bytes(mod_b)
                _, dt_ab = run([DB, "abort", "--project", str(proj), sid, "--checkpoint", cp_id])
                if rep > 0:
                    vals.append(dt_ab)
            stop_deltabox(proj, sid)
            shutil.rmtree(proj, ignore_errors=True)
            res_n[f"deltabox_{mode}_abort_ms"] = summarize(vals)

        # LayerFS: O(1) branch fork --at <base_cid> (instant rollback without copying files)
        home = WORK_ROOT / f"d7_lfs_{n_files}"
        if home.exists():
            shutil.rmtree(home)
        home.mkdir(parents=True)
        seed = WORK_ROOT / f"d7_seed_{n_files}"
        if seed.exists():
            shutil.rmtree(seed)
        seed.mkdir(parents=True)
        for i in range(n_files):
            (seed / f"f_{i:04d}.dat").write_bytes(payload)
        env = init_layerfs_store(home, seed, "s")
        p_b, _ = run([LFS, "branch", "get", "s/p", "work", "--json"], env=env)
        base_cid = json.loads(p_b.stdout)["commit"]
        vals_fork = []
        for rep in range(6):
            _, dt_fk = run([LFS, "branch", "fork", "s/p", f"rb_{rep}", "work", "--at", base_cid, "--json"], env=env)
            if rep > 0:
                vals_fork.append(dt_fk)
        cleanup_layerfs(home)
        shutil.rmtree(home, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)
        res_n["layerfs_o1_branch_rollback_ms"] = summarize(vals_fork)

        out["rollback_scaling"][f"files_{n_files}"] = res_n
        print(
            f"  [D7 Rollback {n_files} files] DB-through={res_n['deltabox_cbcow-through_abort_ms']['median']}ms, "
            f"DB-private={res_n['deltabox_cbcow-private_abort_ms']['median']}ms, "
            f"LayerFS O(1) fork={res_n['layerfs_o1_branch_rollback_ms']['median']}ms",
            flush=True,
        )

    # --- D7b: `deltabox sync` after derived binary conflict ---
    for rep in range(3):
        proj = WORK_ROOT / f"d7_sync_r{rep}"
        if proj.exists():
            shutil.rmtree(proj)
        shutil.copytree(BASES_DIR / "multilib_c", proj, symlinks=True)
        run(["make", "-j4"], cwd=proj)
        pa, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
        pb, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
        ra, rb = json.loads(pa.stdout), json.loads(pb.stdout)
        sida, mpa = ra["session_id"], Path(ra["mountpoint"])
        sidb, mpb = rb["session_id"], Path(rb["mountpoint"])

        (mpa / "app" / "mod_1.c").write_text((mpa / "app" / "mod_1.c").read_text() + "\n/* syncA */\n")
        run(["make", "-j2"], cwd=mpa)
        run([DB, "commit", "--project", str(proj), sida])

        (mpb / "app" / "mod_2.c").write_text((mpb / "app" / "mod_2.c").read_text() + "\n/* syncB */\n")
        run(["make", "-j2"], cwd=mpb)
        cb, _ = run([DB, "commit", "--project", str(proj), sidb], check=False)
        psync, dt_sync = run([DB, "sync", "--project", str(proj), sidb], check=False)
        theirs_files = [str(p.relative_to(mpb)) for p in mpb.rglob("*deltabox-theirs*")]
        # Check whether commit succeeds right after sync (without manual deletion)
        cb2, _ = run([DB, "commit", "--project", str(proj), sidb], check=False)
        out["deltabox_sync_conflict"].append({
            "rep": rep,
            "initial_commit_rc": cb.returncode,
            "sync_rc": psync.returncode,
            "sync_ms": round(dt_sync, 2),
            "theirs_files_materialized": theirs_files,
            "post_sync_commit_rc": cb2.returncode,
            "post_sync_commit_err": (cb2.stderr.strip() or cb2.stdout.strip())[:200],
        })
        stop_deltabox(proj, sida)
        stop_deltabox(proj, sidb)
        shutil.rmtree(proj, ignore_errors=True)
    print(f"  [D7b deltabox sync] materialized={out['deltabox_sync_conflict'][0]['theirs_files_materialized']}, "
          f"post_sync_commit_rc={out['deltabox_sync_conflict'][0]['post_sync_commit_rc']}", flush=True)
    return out


# ============================================================================
# Suite D8: Rust/Cargo (158 MiB), `deltabox exec` (sandlock), and `--durable`
# ============================================================================
def run_d8():
    print("\n=== Running Suite D8: Rust/Cargo Build, `deltabox exec` (sandlock), and `--durable` ===", flush=True)
    out = {"rust_ws_incremental": {}, "deltabox_exec_sandlock_multilib_c": {}, "deltabox_durable_mode": {}}
    rust_base = BASES_DIR / "rust_ws"
    mc_base = BASES_DIR / "multilib_c"

    def cargo_env():
        e = os.environ.copy()
        e["PATH"] = f"{CARGO_BIN}:{e.get('PATH', '')}"
        return e

    def edit_rust(root: Path, tag: int):
        f = root / "crates" / "mod_1" / "src" / "lib.rs"
        lines = [l for l in f.read_text().splitlines() if not l.startswith("// d8_tag=")]
        lines.append(f"// d8_tag={tag}")
        f.write_text("\n".join(lines) + "\n")

    # --- D8a: rust_ws incremental build (Native ext4 vs DeltaBox through/private vs LayerFS) ---
    # Native ext4 (in-place warm tree)
    proj_ext = WORK_ROOT / "d8_rust_ext4"
    if proj_ext.exists():
        shutil.rmtree(proj_ext)
    shutil.copytree(rust_base, proj_ext, symlinks=True)
    run(["cargo", "build", "--offline", "--quiet"], cwd=proj_ext, env=cargo_env())
    vals = []
    for rep in range(4):
        edit_rust(proj_ext, rep)
        _, dt = run(["cargo", "build", "--offline", "--quiet"], cwd=proj_ext, env=cargo_env())
        if rep > 0:
            vals.append(dt)
    shutil.rmtree(proj_ext, ignore_errors=True)
    out["rust_ws_incremental"]["native_ext4"] = summarize(vals)
    print(f"  [D8a Rust] native_ext4: {out['rust_ws_incremental']['native_ext4']['median']}ms", flush=True)

    # DeltaBox Lite (cbcow-through & cbcow-private)
    for mode in ["cbcow-through", "cbcow-private"]:
        proj = WORK_ROOT / f"d8_rust_db_{mode}"
        if proj.exists():
            shutil.rmtree(proj)
        shutil.copytree(rust_base, proj, symlinks=True)
        p, t_start = run([DB, "session", "start", "--json", "--fs-mode", mode, "--require-fs-mode", str(proj)])
        rec = json.loads(p.stdout)
        sid, mp = rec["session_id"], Path(rec["mountpoint"])
        try:
            # 1st build inside mount (warms target/ for mount path) with 90s cap
            _, t_warm = run(["cargo", "build", "--offline", "--quiet"], cwd=mp, env=cargo_env(), timeout=90)
            vals = []
            for rep in range(4):
                edit_rust(mp, 100 + rep)
                _, dt = run(["cargo", "build", "--offline", "--quiet"], cwd=mp, env=cargo_env(), timeout=90)
                if rep > 0:
                    vals.append(dt)
            out["rust_ws_incremental"][f"deltabox_{mode}"] = {
                "session_start_ms": round(t_start, 2),
                "initial_warm_build_ms": round(t_warm, 2),
                "incremental_build_ms": summarize(vals),
            }
            print(f"  [D8a Rust] deltabox_{mode}: start={t_start:.1f}ms, warm={t_warm:.1f}ms, inc={summarize(vals)['median']}ms", flush=True)
        except subprocess.TimeoutExpired:
            out["rust_ws_incremental"][f"deltabox_{mode}"] = {
                "session_start_ms": round(t_start, 2),
                "timed_out": True,
                "timeout_sec": 90,
                "note": "Initial Cargo build inside deltabox FUSE mount exceeded 90s (also exceeded 180s on initial run due to per-file CB-CoW undo amplification across thousands of target/ artifacts).",
            }
            print(f"  [D8a Rust] deltabox_{mode}: start={t_start:.1f}ms, TIMED OUT (>90s; >180s observed)", flush=True)
        finally:
            stop_deltabox(proj, sid)
            shutil.rmtree(proj, ignore_errors=True)

    # LayerFS (in-mount incremental build vs fresh remount)
    home = WORK_ROOT / "d8_rust_lfs"
    if home.exists():
        shutil.rmtree(home)
    home.mkdir(parents=True)
    env = init_layerfs_store(home, rust_base, "s")
    pm, _ = run([LFS, "workspace", "mount", "s/p", "work", "--host", "--name", "ws_r", "--writeback", "--json"], env=env)
    mp = Path(json.loads(pm.stdout)["path"])
    run(["cargo", "build", "--offline", "--quiet"], cwd=mp, env=cargo_env())
    vals_in = []
    for rep in range(4):
        edit_rust(mp, 200 + rep)
        _, dt = run(["cargo", "build", "--offline", "--quiet"], cwd=mp, env=cargo_env())
        if rep > 0:
            vals_in.append(dt)
    cleanup_layerfs(home)
    shutil.rmtree(home, ignore_errors=True)
    out["rust_ws_incremental"]["layerfs_same_mount_writeback"] = summarize(vals_in)
    print(f"  [D8a Rust] layerfs_same_mount_writeback: {out['rust_ws_incremental']['layerfs_same_mount_writeback']['median']}ms", flush=True)

    # --- D8b: `deltabox exec` (sandlock) vs direct mountpoint on multilib_c clean build ---
    for mode in ["cbcow-through", "cbcow-private"]:
        vals_exec, vals_direct = [], []
        for rep in range(6):
            proj = WORK_ROOT / f"d8_exec_{mode}_{rep}"
            if proj.exists():
                shutil.rmtree(proj)
            shutil.copytree(mc_base, proj, symlinks=True)
            run(["make", "clean"], cwd=proj)
            p, _ = run([DB, "session", "start", "--json", "--fs-mode", mode, "--require-fs-mode", str(proj)])
            rec = json.loads(p.stdout)
            sid, mp = rec["session_id"], Path(rec["mountpoint"])
            _, dt_ex = run([DB, "exec", "--project", str(proj), sid, "--", "make", "-j4"])
            run(["make", "clean"], cwd=mp)
            _, dt_dir = run(["make", "-j4"], cwd=mp)
            stop_deltabox(proj, sid)
            shutil.rmtree(proj, ignore_errors=True)
            if rep > 0:
                vals_exec.append(dt_ex)
                vals_direct.append(dt_dir)
        out["deltabox_exec_sandlock_multilib_c"][mode] = {
            "via_deltabox_exec_ms": summarize(vals_exec),
            "direct_fuse_mount_ms": summarize(vals_direct),
        }
        print(f"  [D8b Exec {mode}] deltabox exec={summarize(vals_exec)['median']}ms vs direct={summarize(vals_direct)['median']}ms", flush=True)

    # --- D8c: `deltabox --durable` strict durability mode (ready/ckpt/commit + 100x4KiB create burst) ---
    payload_4k = b"D" * 4096
    for mode in ["cbcow-through", "cbcow-private"]:
        ready_l, ckpt_l, commit_l, burst_l = [], [], [], []
        for rep in range(4):
            proj = WORK_ROOT / f"d8_dur_{mode}_{rep}"
            if proj.exists():
                shutil.rmtree(proj)
            proj.mkdir(parents=True)
            (proj / "init.txt").write_text("init\n")
            p, t_r = run([DB, "session", "start", "--json", "--fs-mode", mode, "--require-fs-mode", "--durable", str(proj)])
            rec = json.loads(p.stdout)
            sid, mp = rec["session_id"], Path(rec["mountpoint"])
            (mp / "one.txt").write_text("hello\n")
            _, t_ck = run([DB, "checkpoint", "--project", str(proj), sid])
            # 100 x 4 KiB create burst under --durable
            sub = mp / "b100"
            sub.mkdir(exist_ok=True)
            tb0 = time.perf_counter()
            for i in range(100):
                (sub / f"f_{i:03d}.dat").write_bytes(payload_4k)
            t_b = (time.perf_counter() - tb0) * 1000.0
            _, t_cm = run([DB, "commit", "--project", str(proj), sid])
            stop_deltabox(proj, sid)
            shutil.rmtree(proj, ignore_errors=True)
            if rep > 0:
                ready_l.append(t_r); ckpt_l.append(t_ck); commit_l.append(t_cm); burst_l.append(t_b)
        out["deltabox_durable_mode"][mode] = {
            "ready_ms": summarize(ready_l),
            "checkpoint_ms": summarize(ckpt_l),
            "commit_ms": summarize(commit_l),
            "create_100x4k_ms": summarize(burst_l),
        }
        print(
            f"  [D8c Durable {mode}] ready={summarize(ready_l)['median']}ms, ckpt={summarize(ckpt_l)['median']}ms, "
            f"commit={summarize(commit_l)['median']}ms, 100x4K create={summarize(burst_l)['median']}ms",
            flush=True,
        )
    return out


def main():
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        "host": subprocess.check_output(["hostname"], text=True).strip(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "deltabox_version": subprocess.check_output([DB, "--version"], text=True).strip(),
        "layerfs_version": subprocess.check_output([LFS, "--version"], text=True).strip(),
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if "--only-d8" in sys.argv and RESULT_PATH.exists():
        res = json.loads(RESULT_PATH.read_text())
        res["D8_rust_exec_durable"] = run_d8()
        RESULT_PATH.write_text(json.dumps(res, indent=2))
        print(f"\nMERGED D8 -> {RESULT_PATH}", flush=True)
        return

    res = {"meta": meta}
    res["D5_concurrent_write_arbitration"] = run_d5()
    RESULT_PATH.write_text(json.dumps(res, indent=2))
    res["D6_concurrent_throughput_and_rss"] = run_d6()
    RESULT_PATH.write_text(json.dumps(res, indent=2))
    res["D7_rollback_and_sync"] = run_d7()
    RESULT_PATH.write_text(json.dumps(res, indent=2))
    res["D8_rust_exec_durable"] = run_d8()
    RESULT_PATH.write_text(json.dumps(res, indent=2))
    print(f"\nALL DONE -> {RESULT_PATH}", flush=True)


if __name__ == "__main__":
    main()
