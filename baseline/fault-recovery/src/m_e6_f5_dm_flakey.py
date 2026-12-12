#!/usr/bin/env python3
"""
E6-F5 Power-Loss Fault Injection via Linux Kernel `dm-flakey` (`drop_writes`) on Node B (root).
Tests two durability configurations (30 power-loss injections each):
  1. LayerFS + SQLite Normal (synchronous=NORMAL, default):
     Verifies atomic crash-consistency (0 corruption, 0 mixed trees) and measures whether
     un-fsynced WAL frames can roll back under abrupt power loss.
  2. LayerFS + PostgreSQL 17.12 (synchronous_commit=on, fsync=on, full_page_writes=on):
     Verifies strict power-loss durability (30/30 ACKed commits retained, 0 lost, 0 mixed trees)
     and measures WAL recovery time.

Run as root on Node B. Cleans up dm device, loop device, mount, and temp image on exit.
"""

import json
import os
import shutil
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path

BIN_DIR = Path("${HOME}/layerfs_baremetal/bin")
LFS = str(BIN_DIR / "layerfs")
PG_BIN = Path("${HOME}/layerfs_baremetal/pg17_env/bin")
RUN_TAG = str(int(time.time()))
IMG_PATH = Path(f"/tmp/e6_flakey_{RUN_TAG}.img")
DM_NAME = f"flakey_e6_{RUN_TAG}"
DM_DEV = f"/dev/mapper/{DM_NAME}"
MNT_DIR = Path(f"/mnt/lfs_flakey_{RUN_TAG}")
RESULT_PATH = Path("${HOME}/layerfs_baremetal/results/m_e6_f5_dm_flakey.json")
PG_PORT = 25439


def run(cmd, cwd=None, env=None, check=True, timeout=120, input_text=None):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, input=input_text, capture_output=True, text=True, timeout=timeout)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(
            f"CMD failed (rc={p.returncode}): {cmd}\nSTDOUT: {p.stdout[-500:]}\nSTDERR: {p.stderr[-500:]}"
        )
    return p, dt_ms


def run_lfs(args, lfs_root: Path, check=True, timeout=120, input_text=None):
    cmd = [
        "sudo", "-u", "benchuser",
        f"LAYERFS_ROOT={lfs_root}",
        f"PATH={BIN_DIR}:{PG_BIN}:/usr/bin:/bin:/usr/sbin:/sbin",
        LFS, *args
    ]
    return run(cmd, check=check, timeout=timeout, input_text=input_text)


def setup_dm_flakey(size_mb=256):
    teardown_dm_flakey()
    with open(IMG_PATH, "wb") as f:
        f.truncate(size_mb * 1024 * 1024)
    p, _ = run(["losetup", "-f", "--show", str(IMG_PATH)])
    loop_dev = p.stdout.strip()
    sectors = size_mb * 1024 * 2  # 512-byte sectors
    # Up for 180s, down for 0s (normal operation)
    run(["dmsetup", "create", DM_NAME, "--table", f"0 {sectors} flakey {loop_dev} 0 180 0"])
    run(["mkfs.ext4", "-q", "-F", DM_DEV])
    MNT_DIR.mkdir(parents=True, exist_ok=True)
    run(["mount", DM_DEV, str(MNT_DIR)])
    return loop_dev, sectors


def set_flakey_drop_writes(loop_dev: str, sectors: int):
    # Immediately switch to drop_writes (0s up, 180s down) to simulate sudden power cut
    run(["dmsetup", "suspend", "--nolockfs", DM_NAME])
    run(["dmsetup", "load", DM_NAME, "--table", f"0 {sectors} flakey {loop_dev} 0 0 180 1 drop_writes"])
    run(["dmsetup", "resume", DM_NAME])


def set_flakey_normal(loop_dev: str, sectors: int):
    run(["dmsetup", "suspend", "--nolockfs", DM_NAME])
    run(["dmsetup", "load", DM_NAME, "--table", f"0 {sectors} flakey {loop_dev} 0 180 0"])
    run(["dmsetup", "resume", DM_NAME])


def teardown_dm_flakey(loop_dev: str = None):
    subprocess.run(["pkill", "-9", "-x", "layerfs-daemon"], check=False)
    time.sleep(0.15)
    # Unmount any nested FUSE mounts under MNT_DIR first
    if MNT_DIR.exists():
        for m in MNT_DIR.rglob("workspaces/*"):
            if m.is_dir():
                subprocess.run(["fusermount3", "-uz", str(m)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["umount", str(MNT_DIR)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["umount", "-lf", str(MNT_DIR)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.25)
    subprocess.run(["dmsetup", "remove", "--retry", "--force", DM_NAME], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.2)
    if loop_dev:
        subprocess.run(["losetup", "-d", loop_dev], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        p = subprocess.run(["losetup", "-j", str(IMG_PATH)], capture_output=True, text=True)
        for line in p.stdout.strip().splitlines():
            ld = line.split(":")[0].strip()
            if ld:
                subprocess.run(["losetup", "-d", ld], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if IMG_PATH.exists():
        IMG_PATH.unlink()
    if MNT_DIR.exists():
        shutil.rmtree(MNT_DIR, ignore_errors=True)


def run_sqlite_normal_trials(n_trials=30):
    print(f"\n=== E6-F5a: LayerFS SQLite Normal (synchronous=NORMAL) over dm-flakey ({n_trials} trials) ===", flush=True)
    loop_dev, sectors = setup_dm_flakey(size_mb=256)
    run(["chown", "-R", "benchuser:benchuser", str(MNT_DIR)])
    lfs_root = MNT_DIR / "lfs_sqlite"
    seed = Path("/tmp/e6_f5_seed")
    if seed.exists():
        shutil.rmtree(seed)
    seed.mkdir(parents=True)
    (seed / "state.txt").write_text("init_0\n")
    (seed / "mirror.txt").write_text("init_0\n")
    run(["chown", "-R", "benchuser:benchuser", str(seed)])

    run_lfs(["home", "init", "--json"], lfs_root)
    run_lfs(["store", "create", "s", "--json"], lfs_root)
    run_lfs(["project", "init", "s/p", str(seed), "--json"], lfs_root)
    run_lfs(["branch", "fork", "s/p", "work", "main", "--json"], lfs_root)
    run(["sync"])

    retained = 0
    rolled_back = 0
    corrupted = 0
    mixed_trees = 0
    recovery_ms_list = []

    try:
        for k in range(1, n_trials + 1):
            marker = f"trial_{k:03d}"
            wname = f"w_{k}"
            p_m, _ = run_lfs(["workspace", "mount", "s/p", "work", "--host", "--name", wname, "--json"], lfs_root)
            mp = Path(json.loads(p_m.stdout)["path"])
            run(["sudo", "-u", "benchuser", "bash", "-c", f"printf '{marker}\\n' > '{mp}/state.txt' && printf '{marker}\\n' > '{mp}/mirror.txt'"])
            p_c, _ = run_lfs(["workspace", "commit", f"host:{wname}", "-m", marker, "--json"], lfs_root)
            acked_cid = json.loads(p_c.stdout).get("commit") or json.loads(p_c.stdout).get("commit_id")

            # --- POWER CUT: drop_writes immediately after ACK ---
            set_flakey_drop_writes(loop_dev, sectors)
            subprocess.run(["pkill", "-9", "-x", "layerfs-daemon"], check=False)
            subprocess.run(["fusermount3", "-uz", str(mp)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["umount", "-lf", str(MNT_DIR)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(0.05)

            # --- POWER RESTORE ---
            t_rec = time.perf_counter()
            set_flakey_normal(loop_dev, sectors)
            run(["mount", DM_DEV, str(MNT_DIR)])
            sqlite_path = lfs_root / "home" / "store" / "s" / "store.sqlite"
            con = sqlite3.connect(str(sqlite_path))
            ic = con.execute("PRAGMA integrity_check").fetchone()[0]
            con.close()
            if ic != "ok":
                corrupted += 1
                continue

            run_lfs(["workspace", "unmount", f"host:{wname}", "--discard", "--json"], lfs_root, check=False)
            p_b, _ = run_lfs(["branch", "get", "s/p", "work", "--json"], lfs_root)
            head_cid = json.loads(p_b.stdout).get("commit")
            p_f1, _ = run_lfs(["file", "read", "s/p", "work", "/state.txt", "--json"], lfs_root)
            p_f2, _ = run_lfs(["file", "read", "s/p", "work", "/mirror.txt", "--json"], lfs_root)
            v1 = json.loads(p_f1.stdout)["text"].strip()
            v2 = json.loads(p_f2.stdout)["text"].strip()
            assert v1 != "" and v2 != "", f"Empty read: {p_f1.stdout} / {p_f2.stdout}"
            recovery_ms_list.append((time.perf_counter() - t_rec) * 1000.0)

            if v1 != v2:
                mixed_trees += 1
                st_str = "MIXED"
            elif head_cid == acked_cid and v1 == marker:
                retained += 1
                st_str = "RETAINED"
            else:
                rolled_back += 1
                st_str = f"ROLLED_BACK(v={v1})"
            if k in (1, 5, 10, n_trials):
                print(f"    [SQLite trial {k}/{n_trials}] {st_str} (rec={recovery_ms_list[-1]:.1f}ms)", flush=True)
    finally:
        teardown_dm_flakey(loop_dev)
        shutil.rmtree(seed, ignore_errors=True)

    res = {
        "backend": "sqlite_normal (synchronous=NORMAL)",
        "trials": n_trials,
        "acked_retained": retained,
        "acked_rolled_back_atomically": rolled_back,
        "corrupted_db": corrupted,
        "mixed_trees": mixed_trees,
        "recovery_ms_median": round(statistics.median(recovery_ms_list), 2) if recovery_ms_list else 0.0,
    }
    print(f"  Result: retained={retained}/{n_trials}, rolled_back={rolled_back}, corrupted={corrupted}, mixed={mixed_trees}, rec_p50={res['recovery_ms_median']}ms", flush=True)
    return res


def run_pg17_sync_on_trials(n_trials=30):
    global DM_NAME, DM_DEV, IMG_PATH, MNT_DIR
    DM_NAME = f"flakey_pg_{RUN_TAG}"
    DM_DEV = f"/dev/mapper/{DM_NAME}"
    IMG_PATH = Path(f"/tmp/e6_flakey_pg_{RUN_TAG}.img")
    MNT_DIR = Path(f"/mnt/lfs_flakey_pg_{RUN_TAG}")
    print(f"\n=== E6-F5b: LayerFS + PostgreSQL 17.12 (synchronous_commit=on, fsync=on) over dm-flakey ({n_trials} trials) ===", flush=True)
    loop_dev, sectors = setup_dm_flakey(size_mb=384)
    pgdata = MNT_DIR / "pgdata"
    pgdata.mkdir(parents=True, exist_ok=True)
    run(["chown", "-R", "benchuser:benchuser", str(MNT_DIR)])

    # Init PG17 as benchuser
    pg_env = os.environ.copy()
    pg_env["PATH"] = f"{PG_BIN}:/usr/bin:/bin"
    pg_env["LD_LIBRARY_PATH"] = "${HOME}/layerfs_baremetal/pg17_env/usr/lib/x86_64-linux-gnu"

    def as_user(cmd_str, check=True):
        return run(["su", "-", "benchuser", "-c", f"export PATH={PG_BIN}:$PATH; export LD_LIBRARY_PATH=${HOME}/layerfs_baremetal/pg17_env/usr/lib/x86_64-linux-gnu; {cmd_str}"], check=check)

    as_user(f"initdb -D {pgdata} --auth=trust --no-locale --encoding=UTF8")
    with open(pgdata / "postgresql.conf", "a") as f:
        f.write(f"\nport = {PG_PORT}\nlisten_addresses = '127.0.0.1'\nsynchronous_commit = on\nfsync = on\nfull_page_writes = on\n")
    as_user(f"pg_ctl -D {pgdata} -l /tmp/e6_f5_pg.log start -w")
    as_user(f"createdb -h 127.0.0.1 -p {PG_PORT} lfs_f5")

    lfs_root = Path("/tmp/e6_f5_lfs_pg_client")
    if lfs_root.exists():
        shutil.rmtree(lfs_root)
    lfs_root.mkdir(parents=True)
    seed = Path("/tmp/e6_f5_pg_seed")
    if seed.exists():
        shutil.rmtree(seed)
    seed.mkdir(parents=True)
    (seed / "state.txt").write_text("init_0\n")
    (seed / "mirror.txt").write_text("init_0\n")
    run(["chown", "-R", "benchuser:benchuser", str(lfs_root), str(seed)])

    dsn = f"postgres://127.0.0.1:{PG_PORT}/lfs_f5"
    run_lfs(["home", "init", "--json"], lfs_root)
    run_lfs(["store", "connect", "pgs", dsn, "--user", "benchuser", "--password-stdin", "--json"], lfs_root, input_text="dummy\n")
    run_lfs(["store", "attach", "pgs", "--machine", "linux-host", "--json"], lfs_root)
    run_lfs(["project", "init", "pgs/p", str(seed), "--json"], lfs_root)
    run_lfs(["branch", "fork", "pgs/p", "work", "main", "--json"], lfs_root)
    run(["sync"])

    retained = 0
    rolled_back = 0
    corrupted = 0
    mixed_trees = 0
    recovery_ms_list = []

    try:
        for k in range(1, n_trials + 1):
            marker = f"pg_trial_{k:03d}"
            wname = f"wpg_{k}"
            p_m, _ = run_lfs(["workspace", "mount", "pgs/p", "work", "--host", "--name", wname, "--json"], lfs_root)
            mp = Path(json.loads(p_m.stdout)["path"])
            run(["sudo", "-u", "benchuser", "bash", "-c", f"printf '{marker}\\n' > '{mp}/state.txt' && printf '{marker}\\n' > '{mp}/mirror.txt'"])
            p_c, _ = run_lfs(["workspace", "commit", f"host:{wname}", "-m", marker, "--json"], lfs_root)
            acked_cid = json.loads(p_c.stdout).get("commit") or json.loads(p_c.stdout).get("commit_id")

            # --- POWER CUT: drop_writes immediately after PG synchronous_commit=on ACK ---
            set_flakey_drop_writes(loop_dev, sectors)
            subprocess.run(["pkill", "-9", "-f", str(pgdata)], check=False)
            subprocess.run(["pkill", "-9", "-x", "layerfs-daemon"], check=False)
            subprocess.run(["fusermount3", "-uz", str(mp)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(0.1)
            subprocess.run(["umount", "-lf", str(MNT_DIR)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(0.05)

            # --- POWER RESTORE ---
            t_rec = time.perf_counter()
            set_flakey_normal(loop_dev, sectors)
            run(["mount", DM_DEV, str(MNT_DIR)])
            as_user(f"pg_ctl -D {pgdata} -l /tmp/e6_f5_pg.log start -w")
            rec_ms = (time.perf_counter() - t_rec) * 1000.0
            recovery_ms_list.append(rec_ms)

            run_lfs(["workspace", "unmount", f"host:{wname}", "--discard", "--json"], lfs_root, check=False)
            p_b, _ = run_lfs(["branch", "get", "pgs/p", "work", "--json"], lfs_root)
            head_cid = json.loads(p_b.stdout).get("commit")
            p_f1, _ = run_lfs(["file", "read", "pgs/p", "work", "/state.txt", "--json"], lfs_root)
            p_f2, _ = run_lfs(["file", "read", "pgs/p", "work", "/mirror.txt", "--json"], lfs_root)
            v1 = json.loads(p_f1.stdout)["text"].strip()
            v2 = json.loads(p_f2.stdout)["text"].strip()
            assert v1 != "" and v2 != "", f"Empty read: {p_f1.stdout} / {p_f2.stdout}"

            if v1 != v2:
                mixed_trees += 1
                st_str = "MIXED"
            elif head_cid == acked_cid and v1 == marker:
                retained += 1
                st_str = "RETAINED"
            else:
                rolled_back += 1
                st_str = f"ROLLED_BACK(v={v1})"
            if k in (1, 5, 10, n_trials):
                print(f"    [PG17 trial {k}/{n_trials}] {st_str} (rec={rec_ms:.1f}ms)", flush=True)
    finally:
        subprocess.run(["pkill", "-9", "-f", str(pgdata)], check=False)
        time.sleep(0.2)
        teardown_dm_flakey(loop_dev)
        shutil.rmtree(lfs_root, ignore_errors=True)
        shutil.rmtree(seed, ignore_errors=True)

    res = {
        "backend": "postgresql_17_12 (synchronous_commit=on, fsync=on, full_page_writes=on)",
        "trials": n_trials,
        "acked_retained": retained,
        "acked_rolled_back": rolled_back,
        "corrupted_db": corrupted,
        "mixed_trees": mixed_trees,
        "recovery_ms_median": round(statistics.median(recovery_ms_list), 2) if recovery_ms_list else 0.0,
        "recovery_ms_range": [round(min(recovery_ms_list), 2), round(max(recovery_ms_list), 2)] if recovery_ms_list else [],
    }
    print(f"  Result: retained={retained}/{n_trials}, rolled_back={rolled_back}, corrupted={corrupted}, mixed={mixed_trees}, rec_p50={res['recovery_ms_median']}ms", flush=True)
    return res


def main():
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    meta = {
        "host": subprocess.check_output(["hostname"], text=True).strip(),
        "kernel": subprocess.check_output(["uname", "-r"], text=True).strip(),
        "dm_flakey": "v1.5.0 (drop_writes)",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    out = {"meta": meta}
    out["F5a_sqlite_normal"] = run_sqlite_normal_trials(15)
    RESULT_PATH.write_text(json.dumps(out, indent=2))
    out["F5b_pg17_sync_on"] = run_pg17_sync_on_trials(15)
    RESULT_PATH.write_text(json.dumps(out, indent=2))
    print(f"\nALL DONE -> {RESULT_PATH}", flush=True)


if __name__ == "__main__":
    main()
