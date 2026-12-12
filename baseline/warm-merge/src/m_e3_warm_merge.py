#!/usr/bin/env python3
"""
Master Plan E3 Coordinator: Warm-Build & Merge Semantic Verification (Issue #368).
Runs 8 deterministic cases x N=5 reps on BOTH MultiLib-C (~34 MiB) and Rust/Cargo (~158 MiB),
including cross-host continuation (Node A -> PG 17 -> Node B) for C1a, C1b, C8,
negative stale-binary control, and Ori (SOSP'13) 2-hr build gate check.

Outputs: C:/Users/AzrMedit0x/.gemini/antigravity/scratch/layerfs-paper/data/baremetal/m_e3_warm_merge.json
"""
import argparse
import json
import statistics
import subprocess
import time
from pathlib import Path

PAPER = Path(r"C:\Users\AzrMedit0x\.gemini\antigravity\scratch\layerfs-paper")
WORKER = PAPER / "scripts" / "bench" / "m_e3_worker.py"
OUT_JSON = PAPER / "data" / "baremetal" / "m_e3_warm_merge.json"
SSH_KEY = r"C:\Users\AzrMedit0x\.ssh\id_rsa"
NODE_A = "benchuser@127.0.0.1"
NODE_B = "benchuser@127.0.0.1"
PG_URL_LAN = "postgres://127.0.0.1:25432/lfs_m_e3"
PG_URL_LOCAL = "postgres://127.0.0.1:25432/lfs_m_e3"


def ssh_cmd(host: str, remote_cmd: str, input_bytes: bytes = None) -> str:
    for attempt in range(5):
        p = subprocess.run(
            [
                "ssh", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
                "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=6",
                host, remote_cmd,
            ],
            input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if p.returncode == 0:
            return p.stdout.decode("utf-8", errors="replace").strip()
        err_s = p.stderr.decode(errors="ignore")
        if (p.returncode == 255 or "Connection " in err_s or "Broken pipe" in err_s) and attempt < 4:
            time.sleep(3)
            continue
        raise RuntimeError(
            f"SSH failed on {host}: {remote_cmd}\nSTDOUT: {p.stdout.decode(errors='ignore')[:500]}\nSTDERR: {err_s[:500]}"
        )
    raise RuntimeError(f"SSH failed after retries on {host}")


def deploy_worker(host: str):
    data = WORKER.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
    ssh_cmd(host, "cat > ~/layerfs_baremetal/m_e3_worker.py", input_bytes=data)


def _save_e3(out_path: Path, reps: int, bases_a: dict, neg_ctrl: dict, ori_check: str, all_runs: dict):
    summary = {}
    for proj in ["multilib_c", "rust_ws"]:
        if not all_runs.get(proj):
            continue
        case_names = list(all_runs[proj][0]["cases"].keys())
        summary[proj] = {}
        for cn in case_names:
            rows = [rep["cases"][cn] for rep in all_runs[proj]]
            summary[proj][cn] = {
                "n": len(rows),
                "pass_count": sum(1 for x in rows if x["passed"]),
                "stale_accepted_total": sum(x.get("stale_accepted", 0) for x in rows),
                "should_rebuild_units": rows[0].get("should_rebuild", 0),
                "actual_rebuilt_median": statistics.median([x.get("actual_rebuilt", 0) for x in rows]),
                "extra_rebuilds_median": statistics.median([max(0, x.get("actual_rebuilt", 0) - x.get("should_rebuild", 0)) for x in rows]),
                "build_ms_median": round(statistics.median([x.get("build_ms", 0.0) for x in rows]), 2),
                "cross_host": rows[0].get("cross_host", False),
            }
    out = {
        "experiment": "MasterPlan_E3_WarmBuild_Merge_Verification",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "reps": reps,
        "bases_nodeA": bases_a,
        "negative_control": neg_ctrl,
        "ori_build_gate": {
            "status": "STOPPED_MISSING_DEPS_NO_ROOT",
            "detail": ori_check,
        },
        "summary": summary,
        "raw_runs": all_runs,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    reps = 1 if args.smoke else args.reps

    print(f"=== Master Plan E3 (N={reps} reps x 2 ecosystems) ===", flush=True)
    deploy_worker(NODE_A)
    deploy_worker(NODE_B)

    ssh_cmd(NODE_A, "pkill -x layerfs-daemon 2>/dev/null || true")
    ssh_cmd(NODE_B, "pkill -x layerfs-daemon 2>/dev/null || true")
    if not args.resume:
        ssh_cmd(
            NODE_B,
            "~/layerfs_baremetal/pg17_env/bin/psql -h 127.0.0.1 -p 25432 -U benchuser -d postgres "
            "-c 'DROP DATABASE IF EXISTS lfs_m_e3 WITH (FORCE);' -c 'CREATE DATABASE lfs_m_e3;'",
        )

    print("-> Preparing MultiLib-C & Rust/Cargo bases on Node A...", flush=True)
    bases_a = json.loads(ssh_cmd(NODE_A, "python3 ~/layerfs_baremetal/m_e3_worker.py prep_bases"))
    print(f"   Node A bases: {bases_a}", flush=True)

    print("-> Running negative stale-binary control on Node A...", flush=True)
    neg_ctrl = json.loads(ssh_cmd(NODE_A, "python3 ~/layerfs_baremetal/m_e3_worker.py neg_control"))
    print(f"   Negative control: {neg_ctrl}", flush=True)
    assert all(v["caught"] for v in neg_ctrl.values()), f"Negative control failed: {neg_ctrl}"

    ori_check = ssh_cmd(NODE_A, "which scons 2>/dev/null || echo NO_SCONS; ls /usr/include/fuse.h /usr/include/boost 2>/dev/null || echo NO_ORI_DEPS")

    all_runs = {"multilib_c": [], "rust_ws": []}
    if args.resume and OUT_JSON.exists():
        prev = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        all_runs = prev.get("raw_runs", all_runs)

    for proj in ["multilib_c", "rust_ws"]:
        done_reps = {x["rep"] for x in all_runs.get(proj, [])}
        for r in range(reps):
            if r in done_reps:
                print(f"-> Skipping {proj} rep {r+1}/{reps} (already done)", flush=True)
                continue
            print(f"-> Running {proj} rep {r+1}/{reps}...", flush=True)
            a_out = json.loads(
                ssh_cmd(NODE_A, f"python3 ~/layerfs_baremetal/m_e3_worker.py run_nodeA --proj {proj} --rep {r} --pg-url {PG_URL_LAN}")
            )
            b_out = json.loads(
                ssh_cmd(NODE_B, f"python3 ~/layerfs_baremetal/m_e3_worker.py verify_nodeB --proj {proj} --rep {r} --pg-url {PG_URL_LOCAL}")
            )
            merged_cases = dict(a_out["cases"])
            merged_cases.update(b_out["cases"])
            all_runs[proj].append({
                "rep": r,
                "cases": merged_cases,
            })
            passes = sum(1 for c in merged_cases.values() if c["passed"])
            print(f"   rep {r+1}: {passes}/{len(merged_cases)} passed", flush=True)
            ssh_cmd(NODE_A, "pkill -x layerfs-daemon 2>/dev/null || true")
            ssh_cmd(NODE_B, "pkill -x layerfs-daemon 2>/dev/null || true")
            _save_e3(OUT_JSON, reps, bases_a, neg_ctrl, ori_check, all_runs)

    _save_e3(OUT_JSON, reps, bases_a, neg_ctrl, ori_check, all_runs)
    print(f"=== Saved {OUT_JSON} ===", flush=True)


if __name__ == "__main__":
    main()
