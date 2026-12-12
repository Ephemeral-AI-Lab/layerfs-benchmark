#!/usr/bin/env python3
"""
Master Plan E6 (Issue #371): Commit-Boundary Fault Injection & Crash Recovery on Node B.
30 verified hits x 4 scenarios + 30 control:
  0. control_no_fault
  1. F1_pre_commit_kill           (proxy drops COMMIT & SIGKILLs publisher)
  2. F2_post_commit_pre_ack_drop  (proxy waits for CommandComplete("COMMIT"), RSTs client)
  3. F3_post_ack_worker_kill      (SIGKILL publisher+daemon & wipe local overlay <1ms after ACK)
  4. F4_pg_sigkill_crash_recovery (SIGKILL PostgreSQL 17.12 postmaster/backends mid-COMMIT + pg_ctl WAL recovery)
  (F5 dm-flakey power-loss explicitly marked BLOCKED: requires root / block device)

Outputs: ~/layerfs_baremetal/results/m_e6_faults.json
"""
import argparse
import json
import os
import re
import shutil
import signal
import socket
import statistics
import struct
import subprocess
import threading
import time
from pathlib import Path

HOME = Path.home()
BM_DIR = HOME / "layerfs_baremetal"
CLI = str(BM_DIR / "bin" / "layerfs")
PG_BIN = BM_DIR / "pg17_env" / "bin"
PG_DATA = BM_DIR / "work" / "pg17_crosshost"
PG_LOG = BM_DIR / "work" / "pg17_e6_crash.log"
WORK = BM_DIR / "work" / f"m_e6_{int(time.time())}"
OUT_JSON = BM_DIR / "results" / "m_e6_faults.json"

COMMIT_COMPLETE_WIRE = b"C\x00\x00\x00\x0bCOMMIT\x00"


def run_cmd(cmd, env=None, cwd=None, input_text=None, check=True, timeout=45):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, env=env, cwd=cwd, input=input_text, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(f"Failed ({p.returncode}): {cmd}\nSTDOUT: {p.stdout[:300]}\nSTDERR: {p.stderr[:350]}")
    return p, dt_ms


def make_env(lfs_root: Path):
    env = os.environ.copy()
    env["LAYERFS_ROOT"] = str(lfs_root)
    env["PATH"] = f"{BM_DIR / 'bin'}:/usr/bin:/bin:/usr/sbin:/sbin:" + env.get("PATH", "")
    return env


def lfs_json(env, args, input_text=None, check=True):
    p, dt_ms = run_cmd([CLI, *args, "--json"], env=env, input_text=input_text, check=check)
    return (json.loads(p.stdout) if p.stdout.strip() else {}), dt_ms


def patch_lua_coupled(lua_dir: Path):
    for rel, fn, init_v in [("src/lmathlib.c", "lfs_tag_1", 10), ("src/lutf8lib.c", "lfs_tag_2", 10)]:
        fp = lua_dir / rel
        fp.write_text(fp.read_text(encoding="utf-8") + f"\nint {fn}(void) {{ return {init_v}; }}\n", encoding="utf-8")
    bp = lua_dir / "src/lbaselib.c"
    txt = bp.read_text(encoding="utf-8")
    decls = (
        "\nextern int lfs_tag_1(void); extern int lfs_tag_2(void);\n"
        "static int luaB_lfs_probe(lua_State *L) {\n"
        "  char buf[64]; snprintf(buf, sizeof(buf), \"OUT=0_%d_%d_0_0\", lfs_tag_1(), lfs_tag_2());\n"
        "  lua_pushstring(L, buf); return 1;\n}\n"
    )
    anchor = "static const luaL_Reg base_funcs[] = {"
    txt = txt.replace(anchor, decls + "\n" + anchor + '\n  {"lfs_probe", luaB_lfs_probe},', 1)
    bp.write_text(txt, encoding="utf-8")


def set_tag(fp: Path, fn: str, val: int):
    txt = fp.read_text(encoding="utf-8")
    new_txt, n = re.subn(rf"int {fn}\(void\) \{{ return \d+; \}}", f"int {fn}(void) {{ return {val}; }}", txt, count=1)
    assert n == 1
    fp.write_text(new_txt, encoding="utf-8")


class PgWireFaultProxy:
    def __init__(self, listen_port: int = 25437, target_port: int = 25432):
        self.listen_port = listen_port
        self.target_port = target_port
        self.mode = "pass"
        self.armed = False
        self.hit = False
        self.target_pid = None
        self.pg_kill_cb = None
        self.lock = threading.Lock()
        self.stop_evt = threading.Event()
        self.srv = None

    def arm(self, mode: str):
        with self.lock:
            self.mode = mode
            self.armed = (mode != "pass")
            self.hit = False
            self.target_pid = None

    def disarm(self):
        with self.lock:
            self.mode = "pass"
            self.armed = False

    def _rst_close(self, s: socket.socket):
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        except Exception:
            pass
        try:
            s.close()
        except Exception:
            pass

    def _handle(self, cli: socket.socket):
        try:
            srv = socket.create_connection(("127.0.0.1", self.target_port), timeout=15)
        except Exception:
            cli.close()
            return

        state = {"commit_complete_count": 0, "update_branch_seen": False}

        def c2s():
            try:
                while True:
                    data = cli.recv(65536)
                    if not data:
                        break
                    with self.lock:
                        armed = self.armed
                        mode = self.mode
                        tpid = self.target_pid
                    if armed and mode == "pre_commit_kill" and (b"COMMIT" in data or (b"E\x00" in data and state["commit_complete_count"] >= 1)):
                        if state["commit_complete_count"] >= 1 or b"COMMIT" in data:
                            with self.lock:
                                if self.armed and not self.hit:
                                    self.hit = True
                                    self.armed = False
                                    self._rst_close(srv)
                                    self._rst_close(cli)
                                    if tpid:
                                        try:
                                            os.kill(tpid, signal.SIGKILL)
                                        except Exception:
                                            pass
                                    return
                    if armed and mode == "pg_sigkill" and state["commit_complete_count"] >= 1 and (b"COMMIT" in data or b"E\x00" in data):
                        with self.lock:
                            if self.armed and not self.hit:
                                self.hit = True
                                self.armed = False
                                srv.sendall(data)
                                if self.pg_kill_cb:
                                    self.pg_kill_cb()
                                return
                    srv.sendall(data)
            except Exception:
                pass
            finally:
                try:
                    srv.shutdown(socket.SHUT_WR)
                except Exception:
                    pass

        def s2c():
            buf = bytearray()
            try:
                while True:
                    data = srv.recv(65536)
                    if not data:
                        break
                    buf.extend(data)
                    with self.lock:
                        armed = self.armed
                        mode = self.mode
                    if COMMIT_COMPLETE_WIRE in buf:
                        with self.lock:
                            armed = self.armed
                            mode = self.mode
                        if armed:
                            state["commit_complete_count"] += 1
                            if mode == "post_commit_pre_ack_drop" and state["commit_complete_count"] >= 2:
                                with self.lock:
                                    if self.armed and not self.hit:
                                        self.hit = True
                                        self.armed = False
                                        self._rst_close(cli)
                                        try:
                                            srv.close()
                                        except Exception:
                                            pass
                                        return
                        buf.clear()
                    cli.sendall(data)
                    if len(buf) > 4096:
                        del buf[:-256]
            except Exception:
                pass
            finally:
                try:
                    cli.shutdown(socket.SHUT_WR)
                except Exception:
                    pass

        t1 = threading.Thread(target=c2s, daemon=True)
        t2 = threading.Thread(target=s2c, daemon=True)
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        for s in (cli, srv):
            try:
                s.close()
            except Exception:
                pass

    def start(self):
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", self.listen_port))
        self.srv.listen(64)
        self.srv.settimeout(0.5)

        def loop():
            while not self.stop_evt.is_set():
                try:
                    c, _ = self.srv.accept()
                    threading.Thread(target=self._handle, args=(c,), daemon=True).start()
                except socket.timeout:
                    continue
                except Exception:
                    break

        threading.Thread(target=loop, daemon=True).start()

    def stop(self):
        self.stop_evt.set()
        if self.srv:
            try:
                self.srv.close()
            except Exception:
                pass


def sigkill_and_restart_pg() -> float:
    # Kill all postgres processes belonging to pg17_crosshost immediately
    subprocess.run(["pkill", "-9", "-f", str(PG_DATA)], check=False)
    time.sleep(0.1)
    t0 = time.perf_counter()
    subprocess.run(
        [str(PG_BIN / "pg_ctl"), "-D", str(PG_DATA), "-l", str(PG_LOG), "start"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    while True:
        r = subprocess.run([str(PG_BIN / "pg_isready"), "-h", "127.0.0.1", "-p", "25432"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode == 0:
            break
        time.sleep(0.02)
    return (time.perf_counter() - t0) * 1000.0


def verify_branch_state(reader_env: dict, br: str, do_build: bool = True) -> tuple[str, str, float]:
    t0 = time.perf_counter()
    wname = f"vrd_{br}_{int(time.time()*1000) % 100000}"
    m_ans, _ = lfs_json(reader_env, ["workspace", "mount", "s/lua", br, "--host", "--name", wname, "--writeback"])
    try:
        mp = Path(m_ans["path"])
        t1 = re.search(r"lfs_tag_1\(void\) \{ return (\d+); \}", (mp / "src/lmathlib.c").read_text()).group(1)
        t2 = re.search(r"lfs_tag_2\(void\) \{ return (\d+); \}", (mp / "src/lutf8lib.c").read_text()).group(1)
        if t1 == "10" and t2 == "10":
            cls, exp = "old", "OUT=0_10_10_0_0"
        elif t1 == "20" and t2 == "20":
            cls, exp = "new", "OUT=0_20_20_0_0"
        else:
            cls, exp = "mixed", "INVALID_MIXED"
        if do_build:
            run_cmd(["make", "-j2", "linux"], cwd=str(mp))
            out = run_cmd(["./src/lua", "-e", "print(lfs_probe())"], cwd=str(mp))[0].stdout.strip()
            if out != exp:
                cls = f"build_mismatch:{out}"
    finally:
        lfs_json(reader_env, ["workspace", "unmount", f"host:{wname}", "--discard"], check=False)
    return cls, exp, (time.perf_counter() - t0) * 1000.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hits", type=int, default=30)
    ap.add_argument("--only", default="", help="Comma-separated scenario names to run and merge into existing OUT_JSON")
    args = ap.parse_args()
    target_hits = args.hits
    only_set = {x.strip() for x in args.only.split(",") if x.strip()}

    WORK.mkdir(parents=True, exist_ok=True)
    run_cmd([str(PG_BIN / "dropdb"), "-h", "127.0.0.1", "-p", "25432", "-U", "benchuser", "--if-exists", "--force", "lfs_m_e6"])
    run_cmd([str(PG_BIN / "createdb"), "-h", "127.0.0.1", "-p", "25432", "-U", "benchuser", "lfs_m_e6"])

    tarball = BM_DIR / "work" / "lua-5.4.7.tar.gz"
    dl = WORK / "dl"
    dl.mkdir()
    run_cmd(["tar", "-xzf", str(tarball), "-C", str(dl)])
    warm_lua = dl / "lua-5.4.7"
    patch_lua_coupled(warm_lua)
    run_cmd(["make", "-j4", "linux"], cwd=str(warm_lua))
    assert run_cmd(["./src/lua", "-e", "print(lfs_probe())"], cwd=str(warm_lua))[0].stdout.strip() == "OUT=0_10_10_0_0"
    time.sleep(1.2)

    proxy = PgWireFaultProxy(25437, 25432)
    pg_rec_times = []

    def on_pg_kill():
        pg_rec_times.append(sigkill_and_restart_pg())

    proxy.pg_kill_cb = on_pg_kill
    proxy.start()

    rd_home = WORK / "rd_home"
    rd_home.mkdir()
    rd_env = make_env(rd_home)
    lfs_json(rd_env, ["home", "init"])
    lfs_json(rd_env, ["store", "connect", "s", "postgres://127.0.0.1:25432/lfs_m_e6", "--user", "benchuser", "--password-stdin"], input_text="dummy\n")
    lfs_json(rd_env, ["store", "attach", "s", "--machine", "linux-host"])
    lfs_json(rd_env, ["project", "init", "s/lua", str(warm_lua)])

    scenarios = [
        ("control_no_fault", "ctrl"),
        ("F1_pre_commit_kill", "f1"),
        ("F2_post_commit_pre_ack_drop", "f2"),
        ("F3_post_ack_worker_kill", "f3"),
        ("F4_pg_sigkill_crash_recovery", "f4"),
    ]
    summary = {}
    if only_set and OUT_JSON.exists():
        summary = json.loads(OUT_JSON.read_text()).get("scenarios", {})

    for sc, st_tag in scenarios:
        if only_set and sc not in only_set:
            continue
        print(f"=== E6 Scenario: {sc} (target={target_hits} verified hits) ===", flush=True)
        sc_pub_home = WORK / f"pub_home_{sc}"
        sc_pub_home.mkdir(parents=True, exist_ok=True)
        pub_env = make_env(sc_pub_home)
        lfs_json(pub_env, ["home", "init"])
        lfs_json(pub_env, ["store", "connect", "s", "postgres://127.0.0.1:25437/lfs_m_e6", "--user", "benchuser", "--password-stdin"], input_text="dummy\n")
        lfs_json(pub_env, ["store", "attach", "s", "--machine", "linux-host"])

        attempts = hits = ack_cnt = unk_cnt = old_cnt = new_cnt = mixed_cnt = ack_lost_cnt = dup_cnt = fail_cnt = 0
        rec_ms_list = []
        pg_rec_start_idx = len(pg_rec_times)

        while hits < target_hits and attempts < target_hits * 2:
            attempts += 1
            br = f"e6_{st_tag}_{attempts}"
            proxy.disarm()
            lfs_json(rd_env, ["branch", "fork", "s/lua", br, "main"])

            wname = f"w_{st_tag}_{attempts}"
            m_ans, _ = lfs_json(pub_env, ["workspace", "mount", "s/lua", br, "--host", "--name", wname, "--writeback"])
            mp = Path(m_ans["path"])
            set_tag(mp / "src/lmathlib.c", "lfs_tag_1", 20)
            set_tag(mp / "src/lutf8lib.c", "lfs_tag_2", 20)

            if sc == "F1_pre_commit_kill":
                proxy.arm("pre_commit_kill")
            elif sc == "F2_post_commit_pre_ack_drop":
                proxy.arm("post_commit_pre_ack_drop")
            elif sc == "F4_pg_sigkill_crash_recovery":
                proxy.arm("pg_sigkill")

            proc = subprocess.Popen(
                [CLI, "workspace", "commit", f"host:{wname}", "-m", f"coupled_{attempts}", "--json"],
                env=pub_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            if sc == "F1_pre_commit_kill":
                with proxy.lock:
                    proxy.target_pid = proc.pid
            try:
                stdout, stderr = proc.communicate(timeout=20)
                rc = proc.returncode
            except subprocess.TimeoutExpired:
                proc.kill()
                stdout, stderr = proc.communicate()
                rc = -99
            proxy.disarm()

            got_ack = (rc == 0 and "commit" in stdout)
            if got_ack:
                ack_cnt += 1
            else:
                unk_cnt += 1

            if sc in ("F1_pre_commit_kill", "F2_post_commit_pre_ack_drop", "F4_pg_sigkill_crash_recovery"):
                if not proxy.hit:
                    lfs_json(pub_env, ["workspace", "unmount", f"host:{wname}", "--discard"], check=False)
                    continue
                hits += 1
            elif sc == "F3_post_ack_worker_kill":
                if not got_ack:
                    lfs_json(pub_env, ["workspace", "unmount", f"host:{wname}", "--discard"], check=False)
                    continue
                subprocess.run(["pkill", "-9", "-f", f"layerfs-daemon.*{sc_pub_home}"], check=False)
                subprocess.run(["fusermount3", "-uz", str(mp)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                sc_pub_home = WORK / f"pub_home_{sc}_{attempts}"
                sc_pub_home.mkdir(parents=True, exist_ok=True)
                pub_env = make_env(sc_pub_home)
                lfs_json(pub_env, ["home", "init"])
                lfs_json(pub_env, ["store", "connect", "s", "postgres://127.0.0.1:25437/lfs_m_e6", "--user", "benchuser", "--password-stdin"], input_text="dummy\n")
                lfs_json(pub_env, ["store", "attach", "s", "--machine", "linux-host"])
                hits += 1
            else:
                hits += 1

            if hits % 5 == 0 or hits == target_hits:
                print(f"  [{sc}] progress: {hits}/{target_hits} verified hits (attempts={attempts})", flush=True)

            t_rec0 = time.perf_counter()
            if sc == "F4_pg_sigkill_crash_recovery":
                # Ensure PG is up (pg_kill_cb already restarted it synchronously, wait briefly if needed)
                for _ in range(50):
                    if subprocess.run([str(PG_BIN / "pg_isready"), "-h", "127.0.0.1", "-p", "25432"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                        break
                    time.sleep(0.05)

            log_ans = lfs_json(rd_env, ["commit", "list", "s/lua", br])[0]
            commits_list = log_ans.get("commits") or log_ans.get("items") or []
            matching = [c for c in commits_list if f"coupled_{attempts}" in str(c)]
            if len(matching) > 1:
                dup_cnt += 1

            do_build = (hits <= 10) or (sc in ("F3_post_ack_worker_kill", "F4_pg_sigkill_crash_recovery"))
            cls, _, _ = verify_branch_state(rd_env, br, do_build=do_build)
            rec_ms_list.append(round((time.perf_counter() - t_rec0) * 1000.0, 2))

            if cls == "old":
                old_cnt += 1
            elif cls == "new":
                new_cnt += 1
            elif cls == "mixed":
                mixed_cnt += 1
            else:
                fail_cnt += 1

            if got_ack and cls != "new":
                ack_lost_cnt += 1
            if sc == "F1_pre_commit_kill" and cls != "old":
                fail_cnt += 1
            if sc in ("F2_post_commit_pre_ack_drop", "F3_post_ack_worker_kill", "control_no_fault") and cls != "new":
                fail_cnt += 1
            if sc == "F4_pg_sigkill_crash_recovery" and cls not in ("old", "new"):
                fail_cnt += 1

            if sc in ("F2_post_commit_pre_ack_drop", "F4_pg_sigkill_crash_recovery"):
                subprocess.run(["pkill", "-9", "-f", f"layerfs-daemon.*{sc_pub_home}"], check=False)
                subprocess.run(["fusermount3", "-uz", str(mp)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                sc_pub_home = WORK / f"pub_home_{sc}_{attempts}"
                sc_pub_home.mkdir(parents=True, exist_ok=True)
                pub_env = make_env(sc_pub_home)
                lfs_json(pub_env, ["home", "init"])
                lfs_json(pub_env, ["store", "connect", "s", "postgres://127.0.0.1:25437/lfs_m_e6", "--user", "benchuser", "--password-stdin"], input_text="dummy\n")
                lfs_json(pub_env, ["store", "attach", "s", "--machine", "linux-host"])
            elif sc != "F3_post_ack_worker_kill":
                lfs_json(pub_env, ["workspace", "unmount", f"host:{wname}", "--discard"], check=False)

        pg_rec_slice = pg_rec_times[pg_rec_start_idx:]
        summary[sc] = {
            "attempts": attempts,
            "verified_hits": hits,
            "client_ack": ack_cnt,
            "client_unknown_or_err": unk_cnt,
            "recovered_old_tree": old_cnt,
            "recovered_new_tree": new_cnt,
            "recovered_mixed_tree": mixed_cnt,
            "acked_but_lost": ack_lost_cnt,
            "duplicate_commits": dup_cnt,
            "verify_failures": fail_cnt,
            "recovery_ms_median": round(statistics.median(rec_ms_list), 2) if rec_ms_list else 0.0,
            "recovery_ms_range": [min(rec_ms_list), max(rec_ms_list)] if rec_ms_list else [0.0, 0.0],
        }
        if pg_rec_slice:
            summary[sc]["pg_wal_recovery_ms_median"] = round(statistics.median(pg_rec_slice), 2)
            summary[sc]["pg_wal_recovery_ms_range"] = [round(min(pg_rec_slice), 2), round(max(pg_rec_slice), 2)]

    proxy.stop()
    subprocess.run(["pkill", "-x", "layerfs-daemon"], check=False)
    shutil.rmtree(WORK, ignore_errors=True)
    run_cmd([str(PG_BIN / "dropdb"), "-h", "127.0.0.1", "-p", "25432", "-U", "benchuser", "--if-exists", "--force", "lfs_m_e6"], check=False)

    summary["F5_dm_flakey_power_loss"] = {
        "status": "BLOCKED_NO_ROOT",
        "reason": "Requires root CAP_SYS_ADMIN and dedicated block device for dm-flakey",
    }

    out = {
        "experiment": "MasterPlan_E6_Fault_Injection",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "backend": "PostgreSQL 17.12 (synchronous_commit=local)",
        "target_hits": target_hits,
        "scenarios": summary,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"=== Saved {OUT_JSON} ===", flush=True)


if __name__ == "__main__":
    main()
