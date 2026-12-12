#!/usr/bin/env python3
"""
Master Plan E4 (Issue #369): 100-Commit Storage Mechanism Breakdown & Write Amplification on Node B.
Runs on Node B (has ext4 + real /mnt/lfs_btrfs_pool Btrfs).

5 Workloads (100 commits each):
  1. in_place_pwrite         (open r+b + seek + write on 2 Lua .c files)
  2. atomic_rename_over      (tmp -> os.replace on 2 Lua .c files)
  3. cross_path_refactor     (os.rename + edit on 2 Lua .c files)
  4. large_binary_patch      (32 KiB localized edit inside 4 MiB .rlib binary)
  5. incompressible_random   (512 KiB random/incompressible rewrite negative control)

Systems compared:
  - LayerFS-Full (actual LayerFS SQLite Store + FUSE commit + /proc/<pid>/io write_bytes + store compact)
  - LayerFS-ParentPathOnly (same zstd -3 --patch-from encoder, parent same-path base only)
  - LayerFS-NoDelta (same zstd -3 standalone per changed object)
  - Btrfs-Snapshots (real btrfs subvolume snapshot on /mnt/lfs_btrfs_pool)
  - Git-Online & Git-PostGC (git commit x100 + git gc --aggressive)
"""
import argparse
import json
import os
import random
import shutil
import sqlite3
import statistics
import subprocess
import time
from pathlib import Path

HOME = Path.home()
BM_DIR = HOME / "layerfs_baremetal"
CLI = str(BM_DIR / "bin" / "layerfs")
BTRFS_POOL = Path("/mnt/lfs_btrfs_pool")
OUT_JSON = BM_DIR / "results" / "m_e4_storage_breakdown.json"


def run_cmd(cmd, env=None, cwd=None, input_text=None, check=True, timeout=120):
    t0 = time.perf_counter()
    p = subprocess.run(
        cmd, env=env, cwd=cwd, input=input_text,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout,
    )
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(f"Failed ({p.returncode}): {cmd}\nSTDOUT: {p.stdout[:300]}\nSTDERR: {p.stderr[:300]}")
    return p, dt_ms


def make_env(lfs_root: Path):
    env = os.environ.copy()
    env["LAYERFS_ROOT"] = str(lfs_root)
    env["PATH"] = f"{BM_DIR / 'bin'}:/usr/bin:/bin:/usr/sbin:/sbin:" + env.get("PATH", "")
    return env


def lfs_json(env, args, input_text=None, check=True):
    p, dt_ms = run_cmd([CLI, *args, "--json"], env=env, input_text=input_text, check=check)
    return (json.loads(p.stdout) if p.stdout.strip() else {}), dt_ms


def summarize(vals):
    s = sorted(vals)
    n = len(s)
    p95_idx = min(n - 1, max(0, int(round(0.95 * (n - 1)))))
    return {
        "n": n,
        "median_ms": round(statistics.median(s), 2),
        "p95_ms": round(s[p95_idx], 2),
        "min_ms": round(s[0], 2),
        "max_ms": round(s[-1], 2),
    }


def dir_bytes(p: Path) -> int:
    total = 0
    for dp, _, fns in os.walk(p):
        for fn in fns:
            fp = Path(dp) / fn
            try:
                total += fp.stat().st_size
            except OSError:
                pass
    return total


def read_proc_io_write_bytes(pid: int) -> int:
    try:
        for line in Path(f"/proc/{pid}/io").read_text().splitlines():
            if line.startswith("write_bytes:"):
                return int(line.split(":")[1].strip())
    except Exception:
        pass
    return 0


def find_daemon_pid(lfs_root: Path) -> int | None:
    p = subprocess.run(["pgrep", "-f", str(lfs_root)], stdout=subprocess.PIPE, text=True)
    for line in p.stdout.strip().splitlines():
        pid = int(line.strip())
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_text(errors="ignore")
            if "layerfs-daemon" in cmd:
                return pid
        except Exception:
            pass
    return None


def zstd_encode(data_path: Path, out_path: Path, base_path: Path = None) -> tuple[int, float]:
    cmd = ["zstd", "-3", "-q", "-f"]
    if base_path is not None:
        cmd.extend(["--patch-from", str(base_path)])
    cmd.extend([str(data_path), "-o", str(out_path)])
    t0 = time.perf_counter()
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_path.stat().st_size, (time.perf_counter() - t0) * 1000.0


def zstd_decode(zst_path: Path, out_path: Path, base_path: Path = None) -> float:
    cmd = ["zstd", "-d", "-q", "-f"]
    if base_path is not None:
        cmd.extend(["--patch-from", str(base_path)])
    cmd.extend([str(zst_path), "-o", str(out_path)])
    t0 = time.perf_counter()
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return (time.perf_counter() - t0) * 1000.0


def ensure_lua_src(dest: Path):
    lua_src = BM_DIR / "work" / "bases" / "lua_547_src"
    if not lua_src.is_dir():
        lua_tgz = BM_DIR / "work" / "lua-5.4.7.tar.gz"
        if not lua_tgz.is_file():
            raise RuntimeError(f"Missing {lua_tgz}")
        tmp = BM_DIR / "work" / "_lua_e4_ext"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        run_cmd(["tar", "-xzf", str(lua_tgz), "-C", str(tmp)])
        lua_src.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(tmp / "lua-5.4.7" / "src", lua_src)
        shutil.rmtree(tmp)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(lua_src, dest / "src")
    rng = random.Random(42)
    # Add a 4 MiB .rlib artifact + 512 KiB random file
    pat = b"RLIB_ELF_SECTION_DATA_" * 64
    rlib_buf = bytearray()
    for i in range(64):
        rlib_buf.extend(rng.randbytes(65536) if i % 4 == 0 else (pat * 64)[:65536])
    (dest / "libmod.rlib").write_bytes(bytes(rlib_buf))
    (dest / "blob.bin").write_bytes(rng.randbytes(524288))


def apply_step(tree: Path, workload: str, step: int, rng: random.Random) -> tuple[list[tuple[Path, Path | None]], int]:
    """
    Mutate `tree` for commit `step` (0..N-1).
    Returns: ([(new_or_edited_path, previous_hint_path_or_None)], logical_bytes_modified)
    """
    if workload == "in_place_pwrite":
        targets = [tree / "src" / "lmathlib.c", tree / "src" / "lutf8lib.c"]
        mod_bytes = 0
        out = []
        for idx, fp in enumerate(targets):
            data = fp.read_bytes()
            patch = f"\n/* INPLACE_{step:03d}_{idx} */\n".encode()
            pos = max(0, len(data) - 64)
            with open(fp, "r+b") as f:
                f.seek(pos)
                f.write(patch)
            mod_bytes += len(patch)
            out.append((fp, fp))
        return out, mod_bytes

    elif workload == "atomic_rename_over":
        targets = [tree / "src" / "lmathlib.c", tree / "src" / "lutf8lib.c"]
        mod_bytes = 0
        out = []
        for idx, fp in enumerate(targets):
            data = fp.read_bytes()
            new_data = data + f"\n/* ATOMIC_{step:03d}_{idx} */\n".encode()
            tmp = fp.with_suffix(".c.tmp")
            tmp.write_bytes(new_data)
            os.replace(tmp, fp)
            mod_bytes += len(new_data)
            out.append((fp, fp))
        return out, mod_bytes

    elif workload == "cross_path_refactor":
        out = []
        mod_bytes = 0
        for idx, stem in enumerate(["lmathlib", "lutf8lib"]):
            old_name = f"{stem}.c" if step == 0 else f"{stem}_v{step-1:03d}.c"
            new_name = f"{stem}_v{step:03d}.c"
            old_fp = tree / "src" / old_name
            new_fp = tree / "src" / new_name
            data = old_fp.read_bytes()
            old_fp.rename(new_fp)
            new_data = data + f"\n/* REFACTOR_{step:03d}_{idx} */\n".encode()
            new_fp.write_bytes(new_data)
            mod_bytes += len(new_data)
            out.append((new_fp, old_fp))
        return out, mod_bytes

    elif workload == "large_binary_patch":
        fp = tree / "libmod.rlib"
        patch = rng.randbytes(32768)
        offset = 1048576 + (step % 16) * 4096
        with open(fp, "r+b") as f:
            f.seek(offset)
            f.write(patch)
        return [(fp, fp)], len(patch)

    elif workload == "incompressible_random":
        fp = tree / "blob.bin"
        data = rng.randbytes(524288)
        fp.write_bytes(data)
        return [(fp, fp)], len(data)

    raise ValueError(workload)


def measure_sqlite_breakdown(store_dir: Path) -> dict:
    db_size = 0
    wal_size = 0
    payload_bytes = 0
    for dp, _, fns in os.walk(store_dir):
        for fn in fns:
            fp = Path(dp) / fn
            sz = fp.stat().st_size
            if fn.endswith(".db-wal") or fn.endswith("-wal"):
                wal_size += sz
            elif fn.endswith(".db"):
                db_size += sz
                try:
                    con = sqlite3.connect(f"file:{fp}?mode=ro", uri=True)
                    cur = con.cursor()
                    for tbl in ("blob_chunk", "chunk", "pack_entry", "object"):
                        try:
                            r = cur.execute(f"SELECT COALESCE(SUM(LENGTH(data)), 0) FROM {tbl}").fetchone()
                            if r and r[0]:
                                payload_bytes += int(r[0])
                        except Exception:
                            pass
                    con.close()
                except Exception:
                    pass
    total = dir_bytes(store_dir)
    return {
        "total_bytes": total,
        "db_bytes": db_size,
        "wal_bytes": wal_size,
        "payload_bytes": payload_bytes,
        "meta_and_overhead_bytes": max(0, total - payload_bytes),
    }


def run_workload(workload: str, n_commits: int) -> dict:
    wdir = BM_DIR / "work" / f"e4_{workload}"
    if wdir.exists():
        for m in wdir.rglob("w_e4"):
            subprocess.run(["fusermount3", "-uz", str(m)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["pkill", "-x", "layerfs-daemon"], check=False)
        shutil.rmtree(wdir, ignore_errors=True)
    wdir.mkdir(parents=True, exist_ok=True)

    base_tree = wdir / "base"
    ensure_lua_src(base_tree)
    base_logical_bytes = dir_bytes(base_tree)

    # 1. LayerFS-Full
    lfs_home = wdir / "lfs_home"
    env = make_env(lfs_home)
    lfs_json(env, ["home", "init"])
    lfs_json(env, ["store", "create", "s"])
    src_init = wdir / "src_init"
    shutil.copytree(base_tree, src_init)
    lfs_json(env, ["project", "init", "s/p", str(src_init)])
    shutil.rmtree(src_init)

    store_dir = lfs_home
    for pat in ("*.db", "*.sqlite*"):
        found = list(lfs_home.rglob(pat))
        if found:
            store_dir = found[0].parent
            break

    lfs_json(env, ["branch", "fork", "s/p", "work", "main"])
    m_ans, _ = lfs_json(env, ["workspace", "mount", "s/p", "work", "--host", "--name", "w_e4", "--writeback"])
    mnt = Path(m_ans["path"])
    dpid = find_daemon_pid(lfs_home)
    io_start = read_proc_io_write_bytes(dpid) if dpid else 0

    rng_lfs = random.Random(1001)
    commit_lat = []
    commit_ids = []
    logical_mod_total = 0
    for step in range(n_commits):
        _, mod_b = apply_step(mnt, workload, step, rng_lfs)
        logical_mod_total += mod_b
        r_c, dt = lfs_json(env, ["workspace", "commit", "host:w_e4", "-m", f"c{step}"])
        commit_lat.append(dt)
        cid = r_c.get("commit") or r_c.get("commit_id")
        if cid:
            commit_ids.append(cid)

    io_end = read_proc_io_write_bytes(dpid) if dpid else 0
    online_breakdown = measure_sqlite_breakdown(store_dir)
    online_peak_bytes = dir_bytes(store_dir)

    # Read-back latency at commit 1, 50, 100 (via branch fork + file read)
    readback_ms = {}
    for ck_idx in [0, min(49, len(commit_ids) - 1), len(commit_ids) - 1]:
        if ck_idx < len(commit_ids):
            bname = f"rb_{ck_idx}"
            lfs_json(env, ["branch", "fork", "s/p", bname, "work", "--at", commit_ids[ck_idx]])
            t_r = time.perf_counter()
            probe_f = "/blob.bin" if workload == "incompressible_random" else ("/libmod.rlib" if workload == "large_binary_patch" else "/src/linit.c")
            run_cmd([CLI, "file", "read", "s/p", bname, probe_f, "--json"], env=env)
            readback_ms[f"c{ck_idx+1}"] = round((time.perf_counter() - t_r) * 1000.0, 2)

    lfs_json(env, ["workspace", "unmount", "host:w_e4", "--discard"], check=False)
    if dpid:
        try:
            os.kill(dpid, 15)
            time.sleep(0.3)
        except Exception:
            pass
    _, compact_ms = lfs_json(env, ["store", "compact", "s"], check=False)
    steady_breakdown = measure_sqlite_breakdown(store_dir)
    steady_bytes = dir_bytes(store_dir)

    # 2. Same-encoder zstd-3 ablation (ParentPathOnly vs NoDelta vs VFS-Hint)
    enc_dir = wdir / "enc"
    enc_dir.mkdir()
    prev_tree = enc_dir / "prev"
    cur_tree = enc_dir / "cur"
    shutil.copytree(base_tree, prev_tree)
    shutil.copytree(base_tree, cur_tree)
    rng_enc = random.Random(1001)
    nodelta_bytes, nodelta_ms = 0, []
    parent_bytes, parent_ms = 0, []
    vfs_bytes, vfs_ms = 0, []
    parent_hits = 0
    vfs_hits = 0
    total_objs = 0
    tmp_z = enc_dir / "out.zst"

    for step in range(n_commits):
        changed, _ = apply_step(cur_tree, workload, step, rng_enc)
        for new_fp, hint_old_fp in changed:
            total_objs += 1
            rel_new = new_fp.relative_to(cur_tree)
            same_path_prev = prev_tree / rel_new

            sz_nd, dt_nd = zstd_encode(new_fp, tmp_z, None)
            nodelta_bytes += sz_nd
            nodelta_ms.append(dt_nd)

            if same_path_prev.is_file():
                parent_hits += 1
                sz_p, dt_p = zstd_encode(new_fp, tmp_z, same_path_prev)
            else:
                sz_p, dt_p = zstd_encode(new_fp, tmp_z, None)
            parent_bytes += sz_p
            parent_ms.append(dt_p)

            if hint_old_fp is not None:
                rel_hint = hint_old_fp.relative_to(cur_tree)
                hint_prev = prev_tree / rel_hint
                if hint_prev.is_file():
                    vfs_hits += 1
                    sz_v, dt_v = zstd_encode(new_fp, tmp_z, hint_prev)
                else:
                    sz_v, dt_v = sz_nd, dt_nd
            else:
                sz_v, dt_v = sz_nd, dt_nd
            vfs_bytes += sz_v
            vfs_ms.append(dt_v)

        shutil.rmtree(prev_tree)
        shutil.copytree(cur_tree, prev_tree)
    shutil.rmtree(enc_dir)

    # 3. Real Btrfs Snapshots on /mnt/lfs_btrfs_pool
    btrfs_base = BTRFS_POOL / f"e4_{workload}_base"
    btrfs_snaps = BTRFS_POOL / f"e4_{workload}_snaps"
    for p in [btrfs_base, btrfs_snaps]:
        if p.exists():
            subprocess.run(["btrfs", "subvolume", "delete", str(p)], stderr=subprocess.DEVNULL)
            shutil.rmtree(p, ignore_errors=True)
    run_cmd(["btrfs", "subvolume", "create", str(btrfs_base)])
    btrfs_snaps.mkdir(parents=True, exist_ok=True)
    # Copy base into btrfs_base
    for item in base_tree.iterdir():
        dst = btrfs_base / item.name
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)
    run_cmd(["sync"])
    rng_bt = random.Random(1001)
    bt_lat = []
    for step in range(n_commits):
        apply_step(btrfs_base, workload, step, rng_bt)
        t0 = time.perf_counter()
        snap_p = btrfs_snaps / f"s_{step:03d}"
        run_cmd(["btrfs", "subvolume", "snapshot", "-r", str(btrfs_base), str(snap_p)])
        bt_lat.append((time.perf_counter() - t0) * 1000.0)
    run_cmd(["sync"])
    # Measure btrfs fi du -s --raw across base + snaps
    p_du, _ = run_cmd(["btrfs", "filesystem", "du", "-s", "--raw", str(btrfs_base)] + [str(btrfs_snaps / f"s_{i:03d}") for i in range(n_commits)], check=False)
    bt_excl_sum = 0
    bt_total_first = 0
    for idx_l, line in enumerate(p_du.stdout.splitlines()[1:]):
        parts = line.split()
        if len(parts) >= 3 and parts[0].isdigit():
            if idx_l == 0:
                bt_total_first = int(parts[0])
            bt_excl_sum += int(parts[1])
    bt_physical_total = bt_total_first + bt_excl_sum
    # Cleanup btrfs subvolumes to save space on 6G pool
    for i in range(n_commits):
        subprocess.run(["btrfs", "subvolume", "delete", str(btrfs_snaps / f"s_{i:03d}")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["btrfs", "subvolume", "delete", str(btrfs_base)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(btrfs_snaps, ignore_errors=True)

    # 4. Git Online & Post-GC
    git_dir = wdir / "git_repo"
    shutil.copytree(base_tree, git_dir)
    run_cmd(["git", "init", "-q"], cwd=git_dir)
    run_cmd(["git", "config", "user.email", "bench@example.com"], cwd=git_dir)
    run_cmd(["git", "config", "user.name", "bench"], cwd=git_dir)
    run_cmd(["git", "add", "-A"], cwd=git_dir)
    run_cmd(["git", "commit", "-q", "-m", "base"], cwd=git_dir)
    rng_git = random.Random(1001)
    git_lat = []
    for step in range(n_commits):
        apply_step(git_dir, workload, step, rng_git)
        t0 = time.perf_counter()
        run_cmd(["git", "add", "-A"], cwd=git_dir)
        run_cmd(["git", "commit", "-q", "-m", f"c{step}"], cwd=git_dir)
        git_lat.append((time.perf_counter() - t0) * 1000.0)
    git_online_bytes = dir_bytes(git_dir / ".git")
    _, git_gc_ms = run_cmd(["git", "gc", "--aggressive", "--quiet"], cwd=git_dir)
    git_postgc_bytes = dir_bytes(git_dir / ".git")

    shutil.rmtree(wdir, ignore_errors=True)

    return {
        "workload": workload,
        "n_commits": n_commits,
        "base_logical_bytes": base_logical_bytes,
        "logical_modified_bytes": logical_mod_total,
        "layerfs_full": {
            "online_peak_bytes": online_peak_bytes,
            "steady_post_compact_bytes": steady_bytes,
            "compact_ms": round(compact_ms, 2),
            "online_breakdown": online_breakdown,
            "steady_breakdown": steady_breakdown,
            "daemon_proc_write_bytes": max(0, io_end - io_start),
            "write_amp_vs_logical_mod": round(max(0, io_end - io_start) / max(1, logical_mod_total), 2),
            "commit_latency": summarize(commit_lat),
            "readback_ms": readback_ms,
        },
        "encoder_ablation": {
            "total_objects": total_objs,
            "nodelta_zstd_bytes": nodelta_bytes,
            "nodelta_encode_ms": summarize(nodelta_ms),
            "parent_path_bytes": parent_bytes,
            "parent_hits": parent_hits,
            "parent_encode_ms": summarize(parent_ms),
            "vfs_hint_bytes": vfs_bytes,
            "vfs_hits": vfs_hits,
            "vfs_encode_ms": summarize(vfs_ms),
        },
        "btrfs_snapshots": {
            "physical_total_bytes": bt_physical_total,
            "exclusive_delta_bytes": bt_excl_sum,
            "commit_latency": summarize(bt_lat),
        },
        "git": {
            "online_bytes": git_online_bytes,
            "post_gc_bytes": git_postgc_bytes,
            "gc_ms": round(git_gc_ms, 2),
            "commit_latency": summarize(git_lat),
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--commits", type=int, default=100)
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    n_commits = 10 if args.smoke else args.commits

    workloads = [
        "in_place_pwrite",
        "atomic_rename_over",
        "cross_path_refactor",
        "large_binary_patch",
        "incompressible_random",
    ]
    res = {
        "experiment": "MasterPlan_E4_Storage_Breakdown",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "n_commits": n_commits,
        "host": os.uname().nodename,
        "workloads": {},
    }
    for wl in workloads:
        print(f"-> Running E4 workload={wl} (n_commits={n_commits})...", flush=True)
        res["workloads"][wl] = run_workload(wl, n_commits)
        r = res["workloads"][wl]
        print(
            f"   LFS peak={r['layerfs_full']['online_peak_bytes']/1e6:.2f}MB "
            f"steady={r['layerfs_full']['steady_post_compact_bytes']/1e6:.2f}MB "
            f"WA={r['layerfs_full']['write_amp_vs_logical_mod']}x | "
            f"Btrfs={r['btrfs_snapshots']['physical_total_bytes']/1e6:.2f}MB | "
            f"Git online={r['git']['online_bytes']/1e6:.2f}MB postGC={r['git']['post_gc_bytes']/1e6:.2f}MB",
            flush=True,
        )

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"=== Saved {OUT_JSON} ===", flush=True)


if __name__ == "__main__":
    main()
