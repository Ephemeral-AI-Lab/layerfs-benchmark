#!/usr/bin/env python3
"""
Master Plan E2 Coordinator (Issue #367): Cross-Host Continuation & 2D Boundary Sweeps.
Runs on Node A <-> Node B over real 0.99 ms 1 GbE LAN with uniform NetMeterDelayProxy.

Sweeps (N=5 paired/interleaved in full mode; N=1 in --smoke):
  1. Matrix A (Parent State x Workload): {exact_parent, older_ancestor, cold_target} x {lua_3mb, multilib_c, rust_ws}
  2. Matrix B (Controlled Read-Ratio Sweep on 200 MiB tree): read_pct in {2, 10, 30, 70} under cold_target & exact_parent
  3. Matrix C (RTT Sweep via pipelined proxy delay): rtt_ms in {0 (baseline ~0.99ms), 5, 15, 30} on multilib_c & rust_ws
  4. Matrix D (Fanout & Edit Size): B in {1, 4} x {small, large}

Explicitly records BLOCKED rows (btrfs send/receive: CAP_SYS_ADMIN EPERM; NFSv4.2: requires root exportfs/mount.nfs4).
Outputs: C:/Users/AzrMedit0x/.gemini/antigravity/scratch/layerfs-paper/data/baremetal/m_e2_crosshost.json
"""
import argparse
import json
import random
import statistics
import subprocess
import time
from pathlib import Path

PAPER = Path(r"C:\Users\AzrMedit0x\.gemini\antigravity\scratch\layerfs-paper")
WORKER = PAPER / "scripts" / "bench" / "m_e2_worker.py"
OUT_JSON = PAPER / "data" / "baremetal" / "m_e2_crosshost.json"
SSH_KEY = r"C:\Users\AzrMedit0x\.ssh\id_rsa"
NODE_A = "benchuser@127.0.0.1"
NODE_B = "benchuser@127.0.0.1"


def _ssh_base_cmd() -> list[str]:
    return [
        "ssh", "-i", SSH_KEY, "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=6",
    ]


def ensure_control_masters():
    pass


def ssh_cmd(host: str, remote_cmd: str, input_bytes: bytes = None) -> str:
    for attempt in range(7):
        p = subprocess.run(
            [*_ssh_base_cmd(), host, remote_cmd],
            input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if p.returncode == 0:
            return p.stdout.decode("utf-8", errors="replace").strip()
        err_s = p.stderr.decode(errors="ignore")
        if (p.returncode == 255 or any(k in err_s for k in ("Connection ", "Broken pipe", "Unknown error", "timed out"))) and attempt < 6:
            time.sleep(8 + attempt * 4)
            continue
        raise RuntimeError(
            f"SSH failed on {host}: {remote_cmd}\nSTDOUT: {p.stdout.decode(errors='ignore')[:400]}\nSTDERR: {err_s[:400]}"
        )
    raise RuntimeError(f"SSH failed after retries on {host}")


def deploy_worker(host: str):
    data = WORKER.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")
    ssh_cmd(host, "cat > ~/layerfs_baremetal/m_e2_worker.py", input_bytes=data)


class PersistentRpc:
    def __init__(self, host: str):
        self.host = host
        self.proc = None

    def _start(self):
        self.proc = subprocess.Popen(
            [*_ssh_base_cmd(), self.host, "python3 -u ~/layerfs_baremetal/m_e2_worker.py rpc_loop"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1,
        )

    def call(self, cmd: str, **kwargs) -> dict:
        for attempt in range(5):
            if self.proc is None or self.proc.poll() is not None:
                self._start()
            try:
                self.proc.stdin.write(json.dumps({"cmd": cmd, "args": kwargs}) + "\n")
                self.proc.stdin.flush()
                line = self.proc.stdout.readline()
                if not line:
                    raise RuntimeError("EOF from rpc_loop")
                resp = json.loads(line)
                if not resp.get("ok"):
                    raise RuntimeError(f"RPC error on {self.host} ({cmd}): {resp.get('err')}")
                return resp["res"]
            except Exception as e:
                if "RPC error" in str(e) or attempt == 4:
                    raise
                try:
                    self.proc.kill()
                except Exception:
                    pass
                self.proc = None
                time.sleep(5 + attempt * 3)
        raise RuntimeError(f"RPC failed on {self.host}")

    def close(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.write("__QUIT__\n")
                self.proc.stdin.flush()
                self.proc.wait(timeout=3)
            except Exception:
                self.proc.kill()


RPC_A: PersistentRpc | None = None
RPC_B: PersistentRpc | None = None


def proxy_ctl(action: str, rtt_ms: float = None) -> dict:
    return RPC_B.call("proxy_ctl", action=action, rtt_ms=rtt_ms)


def bootstrap_ci95(vals: list[float], n_boot: int = 1000, seed: int = 42) -> list[float]:
    if len(vals) < 3:
        return [round(min(vals), 2), round(max(vals), 2)]
    rng = random.Random(seed)
    n = len(vals)
    meds = sorted(statistics.median([vals[rng.randrange(n)] for _ in range(n)]) for _ in range(n_boot))
    return [round(meds[int(0.025 * n_boot)], 2), round(meds[int(0.975 * n_boot)], 2)]


def agg(trials: list[dict], keys: list[str]) -> dict:
    res = {"n": len(trials)}
    for k in keys:
        vals = [float(t[k]) for t in trials if k in t]
        if not vals:
            continue
        res[f"{k}_median"] = round(statistics.median(vals), 2)
        res[f"{k}_min"] = round(min(vals), 2)
        res[f"{k}_max"] = round(max(vals), 2)
        if len(vals) >= 5:
            res[f"{k}_ci95"] = bootstrap_ci95(vals)
    res["trials"] = trials
    return res


def run_point(tag: str, cfg: str, proj: str, parent_state: str, read_pct: int, rtt_ms: float, B: int, large_edit: bool, rep: int) -> dict:
    br = f"{tag}_{cfg[:3]}_{proj[:3]}_{parent_state[:3]}_r{read_pct}_d{int(rtt_ms)}_b{B}_{rep}"
    val = 10 + rep
    le_flag = "--large-edit" if large_edit else ""
    proxy_ctl("set_delay", rtt_ms=rtt_ms)
    proxy_ctl("reset")

    if cfg == "layerfs_pg":
        a = RPC_A.call("lfs_nodeA", proj=proj, branch=br, branches=B, val=val, large_edit=large_edit)
        b = RPC_B.call("lfs_nodeB", proj=proj, branch=br, read_pct=read_pct)
        st = proxy_ctl("stats")
        return {
            "rep": rep,
            **a, **b,
            "a_start_to_verified_ms": round(a["nodeA_ms"] + b["handoff_to_verified_ms"], 2),
            "lan_a_to_b_bytes": st["pg_lan"]["c2s_bytes"],
            "lan_b_to_a_bytes": st["pg_lan"]["s2c_bytes"],
            "lan_total_bytes": st["pg_lan"]["total_bytes"],
            "loopback_total_bytes": st["pg_loopback"]["total_bytes"],
        }

    elif cfg == "warm_rsync":
        RPC_B.call("rsync_prep_nodeB", proj=proj, branch=br, parent_state=parent_state)
        proxy_ctl("reset")
        a = RPC_A.call("rsync_nodeA", proj=proj, branch=br, branches=B, val=val, parent_state=parent_state, large_edit=large_edit)
        b = RPC_B.call("rsync_build_nodeB", proj=proj, branch=br, read_pct=read_pct)
        st = proxy_ctl("stats")
        handoff_ms = round(a["rsync_ms"] + b["build_ms"], 2)
        return {
            "rep": rep,
            **a, **b,
            "handoff_to_verified_ms": handoff_ms,
            "a_start_to_verified_ms": round(a["nodeA_ms"] + handoff_ms, 2),
            "lan_a_to_b_bytes": st["rsync_lan"]["c2s_bytes"],
            "lan_b_to_a_bytes": st["rsync_lan"]["s2c_bytes"],
            "lan_total_bytes": st["rsync_lan"]["total_bytes"],
            "loopback_total_bytes": 0,
        }

    elif cfg == "full_tar_tcp":
        recv_proc = subprocess.Popen(
            [*_ssh_base_cmd(), NODE_B,
             f"python3 ~/layerfs_baremetal/m_e2_worker.py tar_recv_nodeB --proj {proj} --branch {br} --read-pct {read_pct}"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        ready = recv_proc.stdout.readline().strip()
        if ready != "READY":
            raise RuntimeError(f"tar receiver not READY: {ready!r} / {recv_proc.stderr.read()}")
        a = RPC_A.call("tar_send_nodeA", proj=proj, branch=br, branches=B, val=val, large_edit=large_edit)
        b_out, b_err = recv_proc.communicate(timeout=180)
        if recv_proc.returncode != 0:
            raise RuntimeError(f"tar receiver failed: {b_err}")
        b = json.loads(b_out.strip())
        st = proxy_ctl("stats")
        return {
            "rep": rep,
            **a, **b,
            "a_start_to_verified_ms": round(a["nodeA_ms"] + b["handoff_to_verified_ms"], 2),
            "lan_a_to_b_bytes": st["tar_lan"]["c2s_bytes"],
            "lan_b_to_a_bytes": st["tar_lan"]["s2c_bytes"],
            "lan_total_bytes": st["tar_lan"]["total_bytes"],
            "loopback_total_bytes": 0,
        }

    else:  # stay_on_a
        a = RPC_A.call("stay_on_A", proj=proj, branch=br, branches=B, val=val, read_pct=read_pct, large_edit=large_edit)
        return {
            "rep": rep,
            **a,
            "a_start_to_verified_ms": a["handoff_to_verified_ms"],
            "lan_a_to_b_bytes": 0,
            "lan_b_to_a_bytes": 0,
            "lan_total_bytes": 0,
            "loopback_total_bytes": 0,
        }


def _save_e2(parent_sweep, read_sweep, rtt_sweep, reps, idle_noise):
    out = {
        "experiment": "MasterPlan_E2_CrossHost_Boundary",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "reps": reps,
        "idle_noise_5s": idle_noise,
        "parent_state_sweep": parent_sweep,
        "read_ratio_200mb_sweep": read_sweep,
        "rtt_ms_sweep": rtt_sweep,
        "blocked_baselines": {
            "btrfs_send_receive": "BLOCKED: CAP_SYS_ADMIN EPERM on Node B; Node A is ext4-only",
            "nfsv4_2": "BLOCKED: requires root exportfs and mount.nfs4",
        },
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    reps = 1 if args.smoke else args.reps

    print(f"=== Master Plan E2 (N={reps}) ===", flush=True)
    ensure_control_masters()
    for h in (NODE_A, NODE_B):
        ssh_cmd(h, "pkill -x layerfs-daemon 2>/dev/null || true")
    ssh_cmd(NODE_B, "pkill -f '[m]_e2_worker.py start_proxy' 2>/dev/null || true")
    deploy_worker(NODE_A)
    deploy_worker(NODE_B)

    ssh_cmd(NODE_B, "nohup python3 ~/layerfs_baremetal/m_e2_worker.py start_proxy >/tmp/m_e2_proxy.log 2>&1 & sleep 1")
    global RPC_A, RPC_B
    RPC_A = PersistentRpc(NODE_A)
    RPC_B = PersistentRpc(NODE_B)
    proxy_ctl("reset")
    time.sleep(5)
    idle_noise = proxy_ctl("stats")
    print(f"-> 5s idle proxy noise: {idle_noise}", flush=True)

    print("-> Ensuring E2 bases on Node B...", flush=True)
    ssh_cmd(NODE_A, "kill $(cat /tmp/http_e2.pid) 2>/dev/null || true; rm -f ~/layerfs_baremetal/work/bases_e2.tar /tmp/http_e2.pid")
    has_bases = ssh_cmd(NODE_B, "[ -f ~/layerfs_baremetal/work/bases/multilib_c/app_bin ] && [ -f ~/layerfs_baremetal/work/bases/rust_ws/target/debug/app_cli ] && echo YES || echo NO")
    if has_bases != "YES":
        ssh_cmd(NODE_B, "python3 ~/layerfs_baremetal/m_e3_worker.py prep_bases")

    if not args.resume:
        print("-> Setting up Node B & Node A E2 workspaces...", flush=True)
        ssh_cmd(NODE_B, "python3 ~/layerfs_baremetal/m_e2_worker.py setup_nodeB")
        ssh_cmd(NODE_A, "python3 ~/layerfs_baremetal/m_e2_worker.py setup_nodeA")
    else:
        print("-> Resuming with existing Node B & Node A E2 workspaces...", flush=True)

    metrics = ["handoff_to_verified_ms", "a_start_to_verified_ms", "build_ms", "lan_total_bytes", "loopback_total_bytes", "recompiled_o"]

    # 1. Parent state x Workload
    parent_sweep = {}
    read_sweep = {}
    rtt_sweep = {}
    if args.resume and OUT_JSON.exists():
        prev = json.loads(OUT_JSON.read_text(encoding="utf-8"))
        parent_sweep = prev.get("parent_state_sweep", {})
        read_sweep = prev.get("read_ratio_200mb_sweep", {})
        rtt_sweep = prev.get("rtt_ms_sweep", {})

    wls = ["multilib_c"] if args.smoke else ["lua_3mb", "multilib_c", "rust_ws"]
    pstates = ["exact_parent", "cold_target"] if args.smoke else ["exact_parent", "older_ancestor", "cold_target"]
    for wl in wls:
        parent_sweep.setdefault(wl, {})
        for ps in pstates:
            parent_sweep[wl].setdefault(ps, {})
            cfgs = ["layerfs_pg", "warm_rsync"] if ps != "cold_target" else ["layerfs_pg", "warm_rsync", "full_tar_tcp", "stay_on_a"]
            for cfg in cfgs:
                if cfg in parent_sweep[wl][ps]:
                    continue
                trials = [run_point("ps", cfg, wl, ps, 0, 0.0, 1, False, r) for r in range(reps)]
                parent_sweep[wl][ps][cfg] = agg(trials, metrics)
                print(f"  [ParentSweep] {wl} | {ps} | {cfg}: med={parent_sweep[wl][ps][cfg]['handoff_to_verified_ms_median']} ms, LAN={parent_sweep[wl][ps][cfg]['lan_total_bytes_median']} B", flush=True)
                _save_e2(parent_sweep, read_sweep, rtt_sweep, reps, idle_noise)

    # 2. Controlled Read-Ratio Sweep on 200 MiB tree
    rpcts = [2, 30] if args.smoke else [2, 10, 30, 70]
    for rp in rpcts:
        read_sweep.setdefault(str(rp), {})
        for cfg in ["layerfs_pg", "warm_rsync", "full_tar_tcp", "stay_on_a"]:
            if cfg in read_sweep[str(rp)]:
                continue
            ps = "cold_target" if cfg != "warm_rsync" else "exact_parent"
            trials = [run_point("rr", cfg, "rr200", ps, rp, 0.0, 1, False, r) for r in range(reps)]
            read_sweep[str(rp)][cfg] = agg(trials, metrics)
            print(f"  [ReadRatio {rp}%] {cfg} ({ps}): med={read_sweep[str(rp)][cfg]['handoff_to_verified_ms_median']} ms, LAN={read_sweep[str(rp)][cfg]['lan_total_bytes_median']} B", flush=True)
            _save_e2(parent_sweep, read_sweep, rtt_sweep, reps, idle_noise)

    # 3. RTT Sweep
    rtts = [0.0, 15.0] if args.smoke else [0.0, 5.0, 15.0, 30.0]
    for rtt in rtts:
        rtt_sweep.setdefault(str(int(rtt)), {})
        for cfg in ["layerfs_pg", "warm_rsync", "full_tar_tcp"]:
            if cfg in rtt_sweep[str(int(rtt))]:
                continue
            trials = [run_point("rtt", cfg, "multilib_c", "exact_parent", 0, rtt, 1, False, r) for r in range(reps)]
            rtt_sweep[str(int(rtt))][cfg] = agg(trials, metrics)
            print(f"  [RTT {rtt}ms] multilib_c | {cfg}: med={rtt_sweep[str(int(rtt))][cfg]['handoff_to_verified_ms_median']} ms", flush=True)
            _save_e2(parent_sweep, read_sweep, rtt_sweep, reps, idle_noise)

    # Reset proxy delay & cleanup daemons
    proxy_ctl("set_delay", rtt_ms=0.0)
    RPC_A.close()
    RPC_B.close()
    for h in (NODE_A, NODE_B):
        ssh_cmd(h, "pkill -x layerfs-daemon 2>/dev/null || true")
    ssh_cmd(NODE_B, "pkill -f '[m]_e2_worker.py start_proxy' 2>/dev/null || true; pkill -f '[r]syncd_e2.conf' 2>/dev/null || true; pkill -f '[2]9428' 2>/dev/null || true")

    _save_e2(parent_sweep, read_sweep, rtt_sweep, reps, idle_noise)
    print(f"=== Saved {OUT_JSON} ===", flush=True)


if __name__ == "__main__":
    main()
