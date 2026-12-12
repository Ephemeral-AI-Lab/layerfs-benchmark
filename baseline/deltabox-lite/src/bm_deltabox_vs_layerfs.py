#!/usr/bin/env python3
"""
Same-host Bare-Metal Benchmark: DeltaBox Lite v0.5.0 vs LayerFS (SQLite Normal) vs Native ext4
Runs strictly serially on Node A (node-a, NVMe ext4, Ubuntu 24.04, Linux 7.0.0).

Suites:
  D1: Readiness, Checkpoint, Commit Latency (34 MiB multilib_c + 500 MiB dep tree, N=5 + 1 warmup)
  D2: FUSE Real Build Overhead (multilib_c clean make -j4, N=5) + Small-File Burst (500 x 4 KiB, N=5)
  D3: 100-Commit Storage Footprint & Commit/Checkpoint Latency (5 E4 trajectories)
  D4: Concurrent cbcow-private Publication & Warm-Build Semantics (E3 C1/C2/C3, N=5)
"""

import json
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BIN_DIR = Path.home() / "layerfs_baremetal" / "bin"
LFS = str(BIN_DIR / "layerfs")
DB = str(BIN_DIR / "deltabox_v050" / "deltabox")
BASES_DIR = Path.home() / "layerfs_baremetal" / "work" / "bases"
WORK_ROOT = Path.home() / "layerfs_baremetal" / "work" / "deltabox_bench"
RESULT_PATH = Path.home() / "layerfs_baremetal" / "results" / "bm_deltabox_vs_layerfs.json"


def run(cmd, cwd=None, env=None, check=True, timeout=180):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(
            f"CMD failed (rc={p.returncode}): {' '.join(cmd)}\nSTDOUT: {p.stdout[-800:]}\nSTDERR: {p.stderr[-800:]}"
        )
    return p, dt_ms


def dir_size_bytes(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for root, dirs, files in os.walk(path, followlinks=False):
        for fn in files:
            fp = os.path.join(root, fn)
            try:
                st = os.lstat(fp)
                total += st.st_blocks * 512
            except OSError:
                pass
    return total


def dir_apparent_bytes(path: Path) -> int:
    total = 0
    if not path.exists():
        return 0
    for root, dirs, files in os.walk(path, followlinks=False):
        for fn in files:
            fp = os.path.join(root, fn)
            try:
                st = os.lstat(fp)
                total += st.st_size
            except OSError:
                pass
    return total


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


def make_env(home_dir: Path):
    env = os.environ.copy()
    env["LAYERFS_ROOT"] = str(home_dir)
    env["PATH"] = f"{BIN_DIR}:/usr/bin:/bin:/usr/sbin:/sbin:{env.get('PATH', '')}"
    return env


def stop_deltabox_session(proj: Path, sid: str):
    run([DB, "session", "stop", "--project", str(proj), sid], check=False)


def cleanup_layerfs(home_dir: Path):
    for m in home_dir.rglob("workspaces/*"):
        if m.is_dir():
            subprocess.run(["fusermount3", "-uz", str(m)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-x", "layerfs-daemon"], check=False)
    time.sleep(0.15)


def find_store_dir(home_dir: Path) -> Path:
    exact = home_dir / "home" / "store" / "s"
    if exact.exists():
        return exact
    found = list(home_dir.rglob("store.sqlite"))
    if found:
        return found[0].parent
    return home_dir


def init_layerfs_store(home_dir: Path, src_dir: Path, store_name="s"):
    env = make_env(home_dir)
    run([LFS, "home", "init", "--json"], env=env)
    run([LFS, "store", "create", store_name, "--json"], env=env)
    run([LFS, "project", "init", f"{store_name}/p", str(src_dir), "--json"], env=env)
    run([LFS, "branch", "fork", f"{store_name}/p", "work", "main", "--json"], env=env)
    return env


def ensure_500mb_tree(path: Path):
    if path.exists() and (path / "MANIFEST_500MB").exists():
        return
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)
    # 2000 files x 256 KiB = 512,000 KiB (~500 MiB)
    rng = random.Random(42)
    chunk_base = bytes(rng.getrandbits(8) for _ in range(4096)) * 64  # 256 KiB
    for i in range(2000):
        sub = path / f"pkg_{i // 50:02d}"
        sub.mkdir(exist_ok=True)
        fp = sub / f"mod_{i:04d}.bin"
        hdr = f"FILE_{i:04d}_".encode()
        with open(fp, "wb") as f:
            f.write(hdr + chunk_base[len(hdr):])
    (path / "MANIFEST_500MB").write_text("2000x256KiB\n")


def find_multilib_c_base() -> Path:
    candidates = [
        BASES_DIR / "multilib_c",
        Path.home() / "layerfs_baremetal" / "work" / "bases" / "multilib_c",
    ]
    for c in candidates:
        if c.exists() and (c / "Makefile").exists():
            return c
    raise FileNotFoundError("multilib_c base not found under ~/layerfs_baremetal/work/bases/multilib_c")


# ============================================================================
# Suite D1: Readiness, Checkpoint, Commit Latency (34 MiB & 500 MiB)
# ============================================================================
def run_d1():
    print("\n=== Running Suite D1: Readiness / Checkpoint / Commit Latency ===", flush=True)
    multilib_base = find_multilib_c_base()
    tree500 = WORK_ROOT / "tree_500mb"
    ensure_500mb_tree(tree500)

    out = {}
    for label, src_tree in [("multilib_c_34mb", multilib_base), ("dep_tree_500mb", tree500)]:
        print(f"  [D1] Dataset: {label}", flush=True)
        res = {}

        # --- DeltaBox Lite: cbcow-through & cbcow-private ---
        for mode in ["cbcow-through", "cbcow-private"]:
            start_ms, ckpt_ms, commit_ms, stop_ms = [], [], [], []
            # 1 warmup + 5 measured
            for rep in range(6):
                proj = WORK_ROOT / f"d1_{label}_{mode}_r{rep}"
                if proj.exists():
                    shutil.rmtree(proj)
                shutil.copytree(src_tree, proj, symlinks=True)

                p, t_start = run([DB, "session", "start", "--json", "--fs-mode", mode, "--require-fs-mode", str(proj)])
                rec = json.loads(p.stdout)
                sid = rec["session_id"]
                mp = Path(rec["mountpoint"])

                # Touch 1 file through FUSE mount
                (mp / "d1_touch.txt").write_text(f"touch_{rep}\n")

                _, t_ckpt = run([DB, "checkpoint", "--project", str(proj), sid])
                _, t_commit = run([DB, "commit", "--project", str(proj), sid])
                _, t_stop = run([DB, "session", "stop", "--project", str(proj), sid])

                shutil.rmtree(proj, ignore_errors=True)
                if rep > 0:
                    start_ms.append(t_start)
                    ckpt_ms.append(t_ckpt)
                    commit_ms.append(t_commit)
                    stop_ms.append(t_stop)
            res[f"deltabox_{mode}"] = {
                "ready_ms": summarize(start_ms),
                "checkpoint_ms": summarize(ckpt_ms),
                "commit_ms": summarize(commit_ms),
                "stop_ms": summarize(stop_ms),
            }
            print(f"    deltabox_{mode}: ready={res[f'deltabox_{mode}']['ready_ms']['median']}ms, "
                  f"ckpt={res[f'deltabox_{mode}']['checkpoint_ms']['median']}ms, "
                  f"commit={res[f'deltabox_{mode}']['commit_ms']['median']}ms", flush=True)

        # --- LayerFS (SQLite Normal, host FUSE) ---
        home = WORK_ROOT / f"d1_lfs_home_{label}"
        if home.exists():
            shutil.rmtree(home)
        home.mkdir(parents=True)
        env = init_layerfs_store(home, src_tree, "s")

        fork_mount_ms, commit_ms, unmount_ms = [], [], []
        for rep in range(6):
            br = f"b_{rep}"
            ws = f"ws_{rep}"
            t0 = time.perf_counter()
            run([LFS, "branch", "fork", "s/p", br, "work", "--json"], env=env)
            p, _ = run([LFS, "workspace", "mount", "s/p", br, "--host", "--name", ws, "--json"], env=env)
            t_ready = (time.perf_counter() - t0) * 1000.0
            mp = Path(json.loads(p.stdout)["path"])

            (mp / "d1_touch.txt").write_text(f"touch_{rep}\n")
            _, t_commit = run([LFS, "workspace", "commit", f"host:{ws}", "-m", f"c{rep}", "--json"], env=env)
            _, t_unmount = run([LFS, "workspace", "unmount", f"host:{ws}", "--discard", "--json"], env=env)

            if rep > 0:
                fork_mount_ms.append(t_ready)
                commit_ms.append(t_commit)
                unmount_ms.append(t_unmount)

        cleanup_layerfs(home)
        shutil.rmtree(home, ignore_errors=True)
        res["layerfs_sqlite_normal"] = {
            "ready_ms": summarize(fork_mount_ms),
            "commit_ms": summarize(commit_ms),
            "unmount_ms": summarize(unmount_ms),
        }
        print(f"    layerfs_sqlite_normal: ready={res['layerfs_sqlite_normal']['ready_ms']['median']}ms, "
              f"commit={res['layerfs_sqlite_normal']['commit_ms']['median']}ms", flush=True)
        out[label] = res

    shutil.rmtree(tree500, ignore_errors=True)
    return out


# ============================================================================
# Suite D2: Real Build Overhead (multilib_c make -j4) & Small-File Burst (E9a)
# ============================================================================
def run_d2():
    print("\n=== Running Suite D2: FUSE Real Build (B4) & Small-File Burst (E9a) ===", flush=True)
    multilib_base = find_multilib_c_base()
    out = {"b4_multilib_c_clean_build": {}, "e9a_small_file_burst_500": {}}

    # ---- B4: multilib_c clean make -j4 ----
    # 1. Native ext4
    vals = []
    for rep in range(6):
        proj = WORK_ROOT / f"d2_ext4_r{rep}"
        if proj.exists():
            shutil.rmtree(proj)
        shutil.copytree(multilib_base, proj, symlinks=True)
        run(["make", "clean"], cwd=proj)
        _, dt = run(["make", "-j4"], cwd=proj)
        shutil.rmtree(proj, ignore_errors=True)
        if rep > 0:
            vals.append(dt)
    out["b4_multilib_c_clean_build"]["native_ext4"] = summarize(vals)
    print(f"  [B4] native_ext4: {out['b4_multilib_c_clean_build']['native_ext4']['median']} ms", flush=True)

    # 2. DeltaBox Lite (cbcow-through, cbcow-private) - direct mountpoint vs deltabox exec
    for mode in ["cbcow-through", "cbcow-private"]:
        vals_mp = []
        for rep in range(6):
            proj = WORK_ROOT / f"d2_db_{mode}_r{rep}"
            if proj.exists():
                shutil.rmtree(proj)
            shutil.copytree(multilib_base, proj, symlinks=True)
            run(["make", "clean"], cwd=proj)
            p, _ = run([DB, "session", "start", "--json", "--fs-mode", mode, "--require-fs-mode", str(proj)])
            rec = json.loads(p.stdout)
            sid = rec["session_id"]
            mp = Path(rec["mountpoint"])
            _, dt = run(["make", "-j4"], cwd=mp)
            stop_deltabox_session(proj, sid)
            shutil.rmtree(proj, ignore_errors=True)
            if rep > 0:
                vals_mp.append(dt)
        out["b4_multilib_c_clean_build"][f"deltabox_{mode}"] = summarize(vals_mp)
        print(f"  [B4] deltabox_{mode}: {out['b4_multilib_c_clean_build'][f'deltabox_{mode}']['median']} ms", flush=True)

    # 3. LayerFS (SQLite Normal, default sync & --writeback if supported)
    home = WORK_ROOT / "d2_lfs_home"
    if home.exists():
        shutil.rmtree(home)
    home.mkdir(parents=True)
    # Prepare clean multilib_c source
    clean_src = WORK_ROOT / "d2_clean_src"
    if clean_src.exists():
        shutil.rmtree(clean_src)
    shutil.copytree(multilib_base, clean_src, symlinks=True)
    run(["make", "clean"], cwd=clean_src)
    env = init_layerfs_store(home, clean_src, "s")

    for lfs_label, extra_flags in [("layerfs_sync", []), ("layerfs_writeback", ["--writeback"])]:
        vals_lfs = []
        supported = True
        for rep in range(6):
            br = f"b_{lfs_label}_{rep}"
            ws = f"ws_{lfs_label}_{rep}"
            run([LFS, "branch", "fork", "s/p", br, "work", "--json"], env=env)
            p, _ = run([LFS, "workspace", "mount", "s/p", br, "--host", "--name", ws, "--json"] + extra_flags, env=env, check=False)
            if p.returncode != 0:
                supported = False
                break
            mp = Path(json.loads(p.stdout)["path"])
            _, dt = run(["make", "-j4"], cwd=mp)
            run([LFS, "workspace", "unmount", f"host:{ws}", "--discard", "--json"], env=env)
            if rep > 0:
                vals_lfs.append(dt)
        if supported:
            out["b4_multilib_c_clean_build"][lfs_label] = summarize(vals_lfs)
            print(f"  [B4] {lfs_label}: {out['b4_multilib_c_clean_build'][lfs_label]['median']} ms", flush=True)
        else:
            out["b4_multilib_c_clean_build"][lfs_label] = {"unsupported": True}

    cleanup_layerfs(home)
    shutil.rmtree(home, ignore_errors=True)
    shutil.rmtree(clean_src, ignore_errors=True)

    # ---- E9a: Small-File Burst (500 x 4 KiB create + read + unlink) ----
    payload_4k = b"X" * 4096

    def burst_500(target_dir: Path):
        sub = target_dir / "burst_dir"
        sub.mkdir(exist_ok=True)
        t0 = time.perf_counter()
        for i in range(500):
            (sub / f"f_{i:04d}.dat").write_bytes(payload_4k)
        t_create = (time.perf_counter() - t0) * 1000.0
        t1 = time.perf_counter()
        for i in range(500):
            _ = (sub / f"f_{i:04d}.dat").read_bytes()
        t_read = (time.perf_counter() - t1) * 1000.0
        t2 = time.perf_counter()
        for i in range(500):
            (sub / f"f_{i:04d}.dat").unlink()
        t_unlink = (time.perf_counter() - t2) * 1000.0
        sub.rmdir()
        return t_create, t_read, t_unlink

    # Native ext4
    c_l, r_l, u_l = [], [], []
    d_ext = WORK_ROOT / "e9a_ext4"
    d_ext.mkdir(parents=True, exist_ok=True)
    for rep in range(6):
        tc, tr, tu = burst_500(d_ext)
        if rep > 0:
            c_l.append(tc); r_l.append(tr); u_l.append(tu)
    shutil.rmtree(d_ext, ignore_errors=True)
    out["e9a_small_file_burst_500"]["native_ext4"] = {
        "create_ms": summarize(c_l), "read_ms": summarize(r_l), "unlink_ms": summarize(u_l)
    }
    print(f"  [E9a] native_ext4: create={summarize(c_l)['median']}ms, read={summarize(r_l)['median']}ms", flush=True)

    # DeltaBox Lite
    for mode in ["cbcow-through", "cbcow-private"]:
        c_l, r_l, u_l = [], [], []
        proj = WORK_ROOT / f"e9a_db_{mode}"
        if proj.exists():
            shutil.rmtree(proj)
        proj.mkdir(parents=True)
        (proj / "init.txt").write_text("init\n")
        p, _ = run([DB, "session", "start", "--json", "--fs-mode", mode, "--require-fs-mode", str(proj)])
        rec = json.loads(p.stdout)
        sid = rec["session_id"]
        mp = Path(rec["mountpoint"])
        for rep in range(6):
            tc, tr, tu = burst_500(mp)
            if rep > 0:
                c_l.append(tc); r_l.append(tr); u_l.append(tu)
        stop_deltabox_session(proj, sid)
        shutil.rmtree(proj, ignore_errors=True)
        out["e9a_small_file_burst_500"][f"deltabox_{mode}"] = {
            "create_ms": summarize(c_l), "read_ms": summarize(r_l), "unlink_ms": summarize(u_l)
        }
        print(f"  [E9a] deltabox_{mode}: create={summarize(c_l)['median']}ms, read={summarize(r_l)['median']}ms", flush=True)

    # LayerFS
    home = WORK_ROOT / "e9a_lfs_home"
    if home.exists():
        shutil.rmtree(home)
    home.mkdir(parents=True)
    seed = WORK_ROOT / "e9a_seed"
    seed.mkdir(parents=True, exist_ok=True)
    (seed / "init.txt").write_text("init\n")
    env = init_layerfs_store(home, seed, "s")
    run([LFS, "branch", "fork", "s/p", "b_e9", "work", "--json"], env=env)
    p, _ = run([LFS, "workspace", "mount", "s/p", "b_e9", "--host", "--name", "ws_e9", "--json"], env=env)
    mp = Path(json.loads(p.stdout)["path"])
    c_l, r_l, u_l = [], [], []
    for rep in range(6):
        tc, tr, tu = burst_500(mp)
        if rep > 0:
            c_l.append(tc); r_l.append(tr); u_l.append(tu)
    cleanup_layerfs(home)
    shutil.rmtree(home, ignore_errors=True)
    shutil.rmtree(seed, ignore_errors=True)
    out["e9a_small_file_burst_500"]["layerfs_sync"] = {
        "create_ms": summarize(c_l), "read_ms": summarize(r_l), "unlink_ms": summarize(u_l)
    }
    print(f"  [E9a] layerfs_sync: create={summarize(c_l)['median']}ms, read={summarize(r_l)['median']}ms", flush=True)
    return out


# ============================================================================
# Suite D3: 100-Commit Storage Footprint & Latency (5 E4 Trajectories)
# ============================================================================
def seed_e4_tree(root: Path, traj: str):
    root.mkdir(parents=True, exist_ok=True)
    if traj in ("inplace_small_edit", "atomic_rename_over", "cross_path_refactor"):
        # 10 C-like source files, ~64 KiB each (~640 KiB total)
        for i in range(10):
            lines = [f"// file {i} line {j:04d} - layerfs benchmark deterministic content\n" for j in range(1000)]
            (root / f"mod_{i:02d}.c").write_text("".join(lines))
    elif traj == "large_binary_patch":
        # 4 MiB deterministic binary file
        rng = random.Random(1337)
        data = bytearray(rng.getrandbits(8) for _ in range(4 * 1024 * 1024))
        (root / "artifact.rlib").write_bytes(data)
    elif traj == "incompressible_random":
        rng = random.Random(2026)
        (root / "blob.bin").write_bytes(bytes(rng.getrandbits(8) for _ in range(512 * 1024)))


def apply_e4_step(root: Path, traj: str, step: int, rng: random.Random):
    if traj == "inplace_small_edit":
        for k in range(2):
            idx = (step * 2 + k) % 10
            fp = root / f"mod_{idx:02d}.c"
            data = bytearray(fp.read_bytes())
            patch = f"// step={step:04d} edit={k}\n".encode()
            pos = (step * 128 + k * 64) % (len(data) - len(patch) - 1)
            data[pos:pos + len(patch)] = patch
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
            prev_tag = f"_r{step - 1}" if step > 0 and (root / f"mod_{idx:02d}_r{step - 1}.c").exists() else ""
            # find current file matching mod_{idx:02d}
            matches = sorted(root.glob(f"mod_{idx:02d}*.c"))
            src = matches[0]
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
        fp = root / "blob.bin"
        fp.write_bytes(bytes(rng.getrandbits(8) for _ in range(512 * 1024)))


def run_d3():
    print("\n=== Running Suite D3: 100-Commit Storage Footprint (E4) ===", flush=True)
    trajs = [
        "inplace_small_edit",
        "atomic_rename_over",
        "cross_path_refactor",
        "large_binary_patch",
        "incompressible_random",
    ]
    out = {}
    for traj in trajs:
        print(f"  [D3] Trajectory: {traj}", flush=True)
        res = {}

        # --- DeltaBox Lite (cbcow-through, 100 checkpoints) ---
        proj = WORK_ROOT / f"d3_db_{traj}"
        if proj.exists():
            shutil.rmtree(proj)
        seed_e4_tree(proj, traj)
        p, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-through", "--require-fs-mode", str(proj)])
        rec = json.loads(p.stdout)
        sid = rec["session_id"]
        mp = Path(rec["mountpoint"])
        rng = random.Random(9001)
        ckpt_lat = []
        for s in range(100):
            apply_e4_step(mp, traj, s, rng)
            _, dt = run([DB, "checkpoint", "--project", str(proj), sid])
            ckpt_lat.append(dt)

        mount_json = json.loads((proj / ".deltabox" / sid / "mount.json").read_text())
        db_state_dir = Path(mount_json["state_dir"]).parent
        deltabox_meta_bytes = dir_size_bytes(proj / ".deltabox")
        deltabox_state_bytes = dir_size_bytes(db_state_dir)
        deltabox_total_history_bytes = deltabox_meta_bytes + deltabox_state_bytes
        deltabox_total_apparent = dir_apparent_bytes(proj / ".deltabox") + dir_apparent_bytes(db_state_dir)
        total_proj_bytes = dir_size_bytes(proj) + deltabox_state_bytes
        # Also measure post-commit (retires undo history)
        _, commit_dt = run([DB, "commit", "--project", str(proj), sid])
        post_commit_bytes = dir_size_bytes(proj / ".deltabox") + dir_size_bytes(db_state_dir)
        stop_deltabox_session(proj, sid)
        shutil.rmtree(proj, ignore_errors=True)
        shutil.rmtree(db_state_dir, ignore_errors=True)

        res["deltabox_cbcow_through_100ckpt"] = {
            "state_dir_disk_bytes": deltabox_state_bytes,
            "project_meta_disk_bytes": deltabox_meta_bytes,
            "history_store_disk_bytes": deltabox_total_history_bytes,
            "history_store_apparent_bytes": deltabox_total_apparent,
            "total_dir_disk_bytes": total_proj_bytes,
            "post_commit_history_disk_bytes": post_commit_bytes,
            "checkpoint_ms": summarize(ckpt_lat),
            "final_commit_ms": round(commit_dt, 2),
        }

        # --- LayerFS (SQLite Normal, 100 commits) ---
        home = WORK_ROOT / f"d3_lfs_{traj}"
        if home.exists():
            shutil.rmtree(home)
        home.mkdir(parents=True)
        seed = WORK_ROOT / f"d3_seed_{traj}"
        if seed.exists():
            shutil.rmtree(seed)
        seed_e4_tree(seed, traj)
        env = init_layerfs_store(home, seed, "s")
        run([LFS, "branch", "fork", "s/p", "b_e4", "work", "--json"], env=env)
        p, _ = run([LFS, "workspace", "mount", "s/p", "b_e4", "--host", "--name", "ws_e4", "--writeback", "--json"], env=env)
        mp = Path(json.loads(p.stdout)["path"])

        rng = random.Random(9001)
        commit_lat = []
        for s in range(100):
            apply_e4_step(mp, traj, s, rng)
            _, dt = run([LFS, "workspace", "commit", "host:ws_e4", "-m", f"s{s}", "--json"], env=env)
            commit_lat.append(dt)

        store_dir = find_store_dir(home)
        online_disk_bytes = dir_size_bytes(store_dir)
        wal_files = list(store_dir.glob("*-wal"))
        wal_bytes = wal_files[0].stat().st_size if wal_files else 0

        run([LFS, "workspace", "unmount", "host:ws_e4", "--discard", "--json"], env=env)
        subprocess.run(["pkill", "-x", "layerfs-daemon"], check=False)
        time.sleep(0.2)
        _, compact_dt = run([LFS, "store", "compact", "s", "--json"], env=env)
        steady_disk_bytes = dir_size_bytes(store_dir)
        cleanup_layerfs(home)
        shutil.rmtree(home, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)

        res["layerfs_sqlite_100commit"] = {
            "online_peak_disk_bytes": online_disk_bytes,
            "wal_bytes_before_compact": wal_bytes,
            "steady_post_compact_disk_bytes": steady_disk_bytes,
            "commit_ms": summarize(commit_lat),
            "compact_ms": round(compact_dt, 2),
        }
        print(
            f"    DeltaBox (state+meta): {deltabox_total_history_bytes/1e6:.2f} MB (post-commit={post_commit_bytes/1e6:.2f} MB, ckpt p50={res['deltabox_cbcow_through_100ckpt']['checkpoint_ms']['median']}ms) | "
            f"LayerFS: online={online_disk_bytes/1e6:.2f} MB (wal={wal_bytes/1e6:.2f} MB), steady={steady_disk_bytes/1e6:.2f} MB (commit p50={res['layerfs_sqlite_100commit']['commit_ms']['median']}ms)",
            flush=True,
        )
        out[traj] = res
    return out


# ============================================================================
# Suite D4: Concurrent cbcow-private Publication & Warm-Build Semantics (E3)
# ============================================================================
def create_tiny_c_warm_project(root: Path):
    """Deterministic warm C project with common.h + mod_1.c + mod_2.c + main.c."""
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
    assert p.stdout.strip() == "M1=11_M2=12_SUM=23", f"Unexpected baseline output: {p.stdout}"


def run_d4():
    print("\n=== Running Suite D4: Concurrent cbcow-private vs LayerFS Warm-Build Semantics (E3) ===", flush=True)
    out = {
        "case1_header_vs_stale_obj": {"reps": 5, "deltabox_stale_accepted": 0, "deltabox_commit_refused": 0, "details": []},
        "case2_shared_binary_conflict": {"reps": 5, "deltabox_second_commit_refused": 0, "details": []},
        "case3_post_commit_history_read": {},
    }

    # --- Case 1: Session A modifies common.h (HDR_VER=10->20) and commits FIRST.
    #             Session B (started from same base) modifies mod2.c (+100) and compiles mod2.o
    #             with OLD common.h (HDR_VER=10) LATER (so mod2.o mtime > common.h mtime), then commits.
    #             Then host runs incremental `make` + `./app`.
    #             Expected clean output: M1=21_M2=122_SUM=143.
    #             Stale output (mod2.o not rebuilt): M1=21_M2=112_SUM=133!
    for rep in range(5):
        proj = WORK_ROOT / f"d4_c1_r{rep}"
        if proj.exists():
            shutil.rmtree(proj)
        create_tiny_c_warm_project(proj)

        pa, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
        pb, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
        ra, rb = json.loads(pa.stdout), json.loads(pb.stdout)
        sida, mpa = ra["session_id"], Path(ra["mountpoint"])
        sidb, mpb = rb["session_id"], Path(rb["mountpoint"])

        # Session A edits common.h (does NOT touch mod2.o)
        (mpa / "common.h").write_text("#ifndef COMMON_H\n#define COMMON_H\n#define HDR_VER 20\n#endif\n")
        ca, _ = run([DB, "commit", "--project", str(proj), sida], check=False)

        # Wait 1.1s so Session B's compile of mod2.o has strictly newer mtime than A's common.h
        time.sleep(1.1)
        (mpb / "mod2.c").write_text('#include "common.h"\nint m2(void) { return HDR_VER + 102; }\n')
        # Session B compiles mod2.o inside its private view (sees old common.h = 10 -> m2()=112)
        run(["gcc", "-c", "mod2.c", "-o", "mod2.o"], cwd=mpb)
        cb, _ = run([DB, "commit", "--project", str(proj), sidb], check=False)

        stop_deltabox_session(proj, sida)
        stop_deltabox_session(proj, sidb)

        if cb.returncode != 0:
            out["case1_header_vs_stale_obj"]["deltabox_commit_refused"] += 1
            out["case1_header_vs_stale_obj"]["details"].append({
                "rep": rep, "commit_b_rc": cb.returncode, "stderr": cb.stderr.strip()[:200]
            })
        else:
            mk, _ = run(["make"], cwd=proj)
            app, _ = run(["./app"], cwd=proj)
            actual = app.stdout.strip()
            expected = "M1=21_M2=122_SUM=143"
            stale = (actual != expected)
            if stale:
                out["case1_header_vs_stale_obj"]["deltabox_stale_accepted"] += 1
            out["case1_header_vs_stale_obj"]["details"].append({
                "rep": rep,
                "commit_a_rc": ca.returncode,
                "commit_b_rc": cb.returncode,
                "make_stdout": mk.stdout.strip(),
                "actual_output": actual,
                "expected_output": expected,
                "stale_binary_accepted": stale,
            })
        shutil.rmtree(proj, ignore_errors=True)

    print(f"  [D4 Case 1] DeltaBox stale_accepted={out['case1_header_vs_stale_obj']['deltabox_stale_accepted']}/5, "
          f"commit_refused={out['case1_header_vs_stale_obj']['deltabox_commit_refused']}/5", flush=True)

    # --- Case 2: Both A and B run `make` (both touch derived artifact `app`) -> path conflict on 2nd commit ---
    for rep in range(5):
        proj = WORK_ROOT / f"d4_c2_r{rep}"
        if proj.exists():
            shutil.rmtree(proj)
        create_tiny_c_warm_project(proj)

        pa, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
        pb, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
        ra, rb = json.loads(pa.stdout), json.loads(pb.stdout)
        sida, mpa = ra["session_id"], Path(ra["mountpoint"])
        sidb, mpb = rb["session_id"], Path(rb["mountpoint"])

        (mpa / "mod1.c").write_text('#include "common.h"\nint m1(void) { return HDR_VER + 11; }\n')
        run(["make"], cwd=mpa)
        ca, _ = run([DB, "commit", "--project", str(proj), sida], check=False)

        (mpb / "mod2.c").write_text('#include "common.h"\nint m2(void) { return HDR_VER + 22; }\n')
        run(["make"], cwd=mpb)
        cb, _ = run([DB, "commit", "--project", str(proj), sidb], check=False)

        if cb.returncode != 0:
            out["case2_shared_binary_conflict"]["deltabox_second_commit_refused"] += 1
        out["case2_shared_binary_conflict"]["details"].append({
            "rep": rep, "commit_a_rc": ca.returncode, "commit_b_rc": cb.returncode,
            "commit_b_err": (cb.stderr.strip() or cb.stdout.strip())[:240]
        })
        stop_deltabox_session(proj, sida)
        stop_deltabox_session(proj, sidb)
        shutil.rmtree(proj, ignore_errors=True)

    print(f"  [D4 Case 2] DeltaBox 2nd commit refused (derived binary conflict)={out['case2_shared_binary_conflict']['deltabox_second_commit_refused']}/5", flush=True)

    # --- Case 3: Post-commit history / abort test (verifying undo history retired on commit) ---
    proj = WORK_ROOT / "d4_c3"
    if proj.exists():
        shutil.rmtree(proj)
    proj.mkdir(parents=True)
    (proj / "f.txt").write_text("v0\n")
    p, _ = run([DB, "session", "start", "--json", "--fs-mode", "cbcow-private", "--require-fs-mode", str(proj)])
    rec = json.loads(p.stdout)
    sid, mp = rec["session_id"], Path(rec["mountpoint"])
    (mp / "f.txt").write_text("v1\n")
    c1, _ = run([DB, "checkpoint", "--project", str(proj), sid])
    cp1_id = json.loads(c1.stdout)["id"]
    (mp / "f.txt").write_text("v2\n")
    run([DB, "commit", "--project", str(proj), sid])
    # Try aborting back to pre-commit checkpoint cp1_id
    ab, _ = run([DB, "abort", "--project", str(proj), sid, "--checkpoint", cp1_id], check=False)
    stop_deltabox_session(proj, sid)
    shutil.rmtree(proj, ignore_errors=True)
    out["case3_post_commit_history_read"] = {
        "pre_commit_checkpoint_id": cp1_id,
        "abort_after_commit_rc": ab.returncode,
        "abort_after_commit_msg": (ab.stderr.strip() or ab.stdout.strip())[:240],
        "history_retired_on_commit": ab.returncode != 0,
    }
    print(f"  [D4 Case 3] History retired on commit: {out['case3_post_commit_history_read']['history_retired_on_commit']} (rc={ab.returncode})", flush=True)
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
    if "--only-d3" in sys.argv and RESULT_PATH.exists():
        results = json.loads(RESULT_PATH.read_text())
        results["D3_e4_100commit_storage"] = run_d3()
        RESULT_PATH.write_text(json.dumps(results, indent=2))
        print(f"\nUPDATED D3 -> {RESULT_PATH}", flush=True)
        return

    results = {"meta": meta}
    results["D1_readiness_commit"] = run_d1()
    results["D2_fuse_build_and_burst"] = run_d2()
    results["D3_e4_100commit_storage"] = run_d3()
    results["D4_e3_concurrent_semantics"] = run_d4()

    RESULT_PATH.write_text(json.dumps(results, indent=2))
    print(f"\nALL DONE -> {RESULT_PATH}", flush=True)


if __name__ == "__main__":
    main()
