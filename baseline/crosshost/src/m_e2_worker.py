#!/usr/bin/env python3
"""
Master Plan E2 Worker (Node A & Node B):
- NetMeterDelayProxy on Node B: uniform bidirectional TCP byte counter + pipelined RTT/2 propagation delay
- Workloads: lua_3mb, multilib_c, rust_ws (~158 MiB), read_ratio_200mb (2%, 10%, 30%, 70%)
- Parent states: exact_parent, older_ancestor (20 commits behind), cold_target (none)
- Configs: layerfs_pg, warm_rsync_common_parent, git_cold, full_tar_tcp, stay_on_a
"""
import argparse
import collections
import http.server
import json
import os
import random
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

HOME = Path.home()
BM_DIR = HOME / "layerfs_baremetal"
CLI = str(BM_DIR / "bin" / "layerfs")
CARGO_BIN = str(HOME / ".cargo" / "bin")
BASES = BM_DIR / "work" / "bases"
E2_WORK = BM_DIR / "work" / "m_e2"
NODE_B_IP = "127.0.0.1"


def run_cmd(cmd, env=None, cwd=None, input_text=None, check=True, timeout=180):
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
    env["CARGO_INCREMENTAL"] = "0"
    env["PATH"] = f"{BM_DIR / 'bin'}:{CARGO_BIN}:/usr/bin:/bin:/usr/sbin:/sbin:" + env.get("PATH", "")
    return env


def lfs_json(env, args, input_text=None, check=True):
    p, dt_ms = run_cmd([CLI, *args, "--json"], env=env, input_text=input_text, check=check)
    return (json.loads(p.stdout) if p.stdout.strip() else {}), dt_ms


class _DelayProxyChannel:
    """Bidirectional TCP byte-counting proxy with pipelined one-way propagation delay."""
    def __init__(self, name: str, listen_host: str, listen_port: int, target_host: str, target_port: int):
        self.name = name
        self.listen_host = listen_host
        self.listen_port = listen_port
        self.target_host = target_host
        self.target_port = target_port
        self.lock = threading.Lock()
        self.c2s_bytes = 0
        self.s2c_bytes = 0
        self.conns = 0
        self.one_way_s = 0.0

    def reset(self):
        with self.lock:
            self.c2s_bytes = 0
            self.s2c_bytes = 0
            self.conns = 0

    def set_rtt_ms(self, rtt_ms: float):
        with self.lock:
            self.one_way_s = max(0.0, float(rtt_ms) / 2000.0)

    def stats(self):
        with self.lock:
            return {
                "c2s_bytes": self.c2s_bytes,
                "s2c_bytes": self.s2c_bytes,
                "total_bytes": self.c2s_bytes + self.s2c_bytes,
                "conns": self.conns,
            }

    def _pipe(self, src: socket.socket, dst: socket.socket, direction: str):
        q = collections.deque()
        cv = threading.Condition()
        done = [False]

        def sender():
            try:
                while True:
                    with cv:
                        while not q and not done[0]:
                            cv.wait()
                        if not q and done[0]:
                            break
                        deliver_at, chunk = q.popleft()
                    now = time.perf_counter()
                    if deliver_at > now:
                        time.sleep(deliver_at - now)
                    dst.sendall(chunk)
            except Exception:
                pass
            finally:
                try:
                    dst.shutdown(socket.SHUT_WR)
                except Exception:
                    pass

        st = threading.Thread(target=sender, daemon=True)
        st.start()
        try:
            while True:
                data = src.recv(65536)
                if not data:
                    break
                with self.lock:
                    ow = self.one_way_s
                    if direction == "c2s":
                        self.c2s_bytes += len(data)
                    else:
                        self.s2c_bytes += len(data)
                deliver_at = time.perf_counter() + ow if ow > 0 else 0.0
                with cv:
                    q.append((deliver_at, data))
                    cv.notify()
        except Exception:
            pass
        finally:
            with cv:
                done[0] = True
                cv.notify_all()
            st.join(timeout=5)

    def _handle(self, cli: socket.socket):
        try:
            srv = socket.create_connection((self.target_host, self.target_port), timeout=15)
        except Exception:
            cli.close()
            return
        with self.lock:
            self.conns += 1
        t1 = threading.Thread(target=self._pipe, args=(cli, srv, "c2s"), daemon=True)
        t2 = threading.Thread(target=self._pipe, args=(srv, cli, "s2c"), daemon=True)
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        cli.close()
        srv.close()

    def start(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((self.listen_host, self.listen_port))
        s.listen(64)

        def accept_loop():
            while True:
                try:
                    c, _ = s.accept()
                    threading.Thread(target=self._handle, args=(c,), daemon=True).start()
                except Exception:
                    break

        threading.Thread(target=accept_loop, daemon=True).start()


def cmd_start_proxy(args):
    channels = {
        "pg_lan": _DelayProxyChannel("pg_lan", "0.0.0.0", 25443, "127.0.0.1", 25432),
        "pg_loopback": _DelayProxyChannel("pg_loopback", "127.0.0.1", 25444, "127.0.0.1", 25432),
        "rsync_lan": _DelayProxyChannel("rsync_lan", "0.0.0.0", 28741, "127.0.0.1", 28740),
        "git_lan": _DelayProxyChannel("git_lan", "0.0.0.0", 29430, "127.0.0.1", 29428),
        "tar_lan": _DelayProxyChannel("tar_lan", "0.0.0.0", 29432, "127.0.0.1", 29431),
    }
    for ch in channels.values():
        ch.start()

    class CtrlHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            pass

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(u.query)
            if u.path == "/reset":
                for ch in channels.values():
                    ch.reset()
                body = json.dumps({"ok": True}).encode()
            elif u.path == "/set_delay":
                rtt = float(qs.get("rtt_ms", ["0"])[0])
                for ch in channels.values():
                    ch.set_rtt_ms(rtt)
                body = json.dumps({"ok": True, "rtt_ms": rtt}).encode()
            elif u.path == "/stats":
                body = json.dumps({k: ch.stats() for k, ch in channels.items()}).encode()
            else:
                body = b'{"error":"unknown"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 29998), CtrlHandler)
    srv.serve_forever()


def cmd_proxy_ctl(args):
    url = f"http://127.0.0.1:29998/{args.action}"
    if args.rtt_ms is not None:
        url += f"?rtt_ms={args.rtt_ms}"
    with urllib.request.urlopen(url, timeout=5) as r:
        print(r.read().decode())


# ---------------------------------------------------------------------------
# E2 Workload Preparation & Operations
# ---------------------------------------------------------------------------
def _make_200mb_tree(dest: Path, lua_base: Path):
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(lua_base, dest)
    deps = dest / "deps_blobs"
    deps.mkdir(exist_ok=True)
    rng = random.Random(2026)
    pat = b"CARGO_RLIB_SECTION_PAYLOAD_" * 128
    # 100 x 2 MiB = 200 MiB (each 2 MiB blob has 25% incompressible + 75% compressible)
    for k in range(100):
        buf = bytearray()
        for blk in range(32):  # 32 * 64 KiB = 2 MiB
            buf.extend(rng.randbytes(65536) if blk % 4 == 0 else (pat * 32)[:65536])
        (deps / f"blob_{k:02d}.rlib").write_bytes(bytes(buf))


def _ensure_e2_bases_nodeB():
    E2_WORK.mkdir(parents=True, exist_ok=True)
    # 1. lua_3mb
    lua3 = E2_WORK / "base_lua_3mb"
    if not (lua3 / "src" / "lua").is_file():
        shutil.rmtree(lua3, ignore_errors=True)
        tmp = E2_WORK / "_tmp_lua"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        run_cmd(["tar", "-xzf", str(BM_DIR / "work" / "lua-5.4.7.tar.gz"), "-C", str(tmp)])
        shutil.move(str(tmp / "lua-5.4.7"), str(lua3))
        shutil.rmtree(tmp)
        for idx, rel in enumerate(["src/lmathlib.c", "src/lutf8lib.c", "src/lzio.c", "src/lmem.c"], 1):
            fp = lua3 / rel
            fp.write_text(fp.read_text() + f"\nint lfs_tag_{idx}(void) {{ return 0; }}\n")
        bp = lua3 / "src" / "lbaselib.c"
        txt = bp.read_text()
        decls = (
            "\nextern int lfs_tag_1(void); extern int lfs_tag_2(void); extern int lfs_tag_3(void); extern int lfs_tag_4(void);\n"
            "int lfs_tag_0(void) { return 0; }\n"
            "static int luaB_lfs_probe(lua_State *L) {\n"
            "  char buf[128]; snprintf(buf, sizeof(buf), \"OUT=%d_%d_%d_%d_%d\", lfs_tag_0(), lfs_tag_1(), lfs_tag_2(), lfs_tag_3(), lfs_tag_4());\n"
            "  lua_pushstring(L, buf); return 1;\n}\n"
        )
        txt = txt.replace("static const luaL_Reg base_funcs[] = {", decls + "\nstatic const luaL_Reg base_funcs[] = {\n  {\"lfs_probe\", luaB_lfs_probe},", 1)
        bp.write_text(txt)
        run_cmd(["make", "-j4", "linux"], cwd=lua3)

    # 2. multilib_c (reuse BASES/multilib_c if present, else copy/build)
    mlib = E2_WORK / "base_multilib_c"
    if not (mlib / "app_bin").is_file():
        if (BASES / "multilib_c" / "app_bin").is_file():
            shutil.copytree(BASES / "multilib_c", mlib)
        else:
            raise RuntimeError("Missing BASES/multilib_c on Node B")

    # 3. rust_ws
    rws = E2_WORK / "base_rust_ws"
    if not (rws / "target" / "debug" / "app_cli").is_file():
        if (BASES / "rust_ws" / "target" / "debug" / "app_cli").is_file():
            shutil.copytree(BASES / "rust_ws", rws)
        else:
            raise RuntimeError("Missing BASES/rust_ws on Node B")

    # 4. read_ratio_200mb
    rr200 = E2_WORK / "base_rr200"
    if not (rr200 / "deps_blobs" / "blob_99.rlib").is_file():
        _make_200mb_tree(rr200, lua3)


def _mutate_tree(proj: str, root: Path, B: int, val_base: int, large_edit: bool = False):
    if proj in ("lua_3mb", "rr200"):
        for idx, rel in enumerate(["src/lbaselib.c", "src/lmathlib.c", "src/lutf8lib.c", "src/lzio.c", "src/lmem.c"][: B + 1]):
            fp = root / rel
            txt = fp.read_text()
            fn = f"lfs_tag_{idx}"
            txt, n = re.subn(rf"int {fn}\(void\) \{{ return \d+; \}}", f"int {fn}(void) {{ return {val_base + idx}; }}", txt, count=1)
            assert n == 1
            fp.write_text(txt)
        if large_edit:
            d = root / "extra_src"
            d.mkdir(exist_ok=True)
            rng = random.Random(val_base)
            for k in range(20):
                (d / f"gen_{k:02d}.bin").write_bytes(rng.randbytes(524288))  # 10 MiB total
    elif proj == "multilib_c":
        fp1 = root / "app" / "mod_1.c"
        fp1.write_text(fp1.read_text().replace("10 * COMMON_FACTOR", f"{10 + val_base} * COMMON_FACTOR"))
        if B >= 2:
            fp2 = root / "app" / "mod_2.c"
            fp2.write_text(fp2.read_text().replace("10 * COMMON_FACTOR", f"{20 + val_base} * COMMON_FACTOR"))
        if large_edit:
            d = root / "extra_src"
            d.mkdir(exist_ok=True)
            rng = random.Random(val_base)
            for k in range(20):
                (d / f"gen_{k:02d}.bin").write_bytes(rng.randbytes(524288))
    elif proj == "rust_ws":
        fp1 = root / "crates" / "mod_1" / "src" / "lib.rs"
        fp1.write_text(re.sub(r"scale\(\d+\)", f"scale({10 + val_base})", fp1.read_text(), count=1))
        if B >= 2:
            fp2 = root / "crates" / "mod_2" / "src" / "lib.rs"
            fp2.write_text(re.sub(r"scale\(\d+\)", f"scale({20 + val_base})", fp2.read_text(), count=1))
        if large_edit:
            d = root / "extra_src"
            d.mkdir(exist_ok=True)
            rng = random.Random(val_base)
            for k in range(20):
                (d / f"gen_{k:02d}.bin").write_bytes(rng.randbytes(524288))


def _build_verify(proj: str, root: Path, env: dict, read_pct: int = 0) -> tuple[float, int]:
    t0 = time.perf_counter()
    recomp = 0
    if proj in ("lua_3mb", "rr200"):
        if read_pct > 0 and (root / "deps_blobs").is_dir():
            import hashlib
            h = hashlib.sha256()
            for k in range(read_pct):  # read_pct out of 100 x 2 MiB blobs
                h.update((root / "deps_blobs" / f"blob_{k:02d}.rlib").read_bytes())
        p, _ = run_cmd(["make", "-j4", "linux"], env=env, cwd=root)
        recomp = len(re.findall(r"gcc\s+.*?-c\s+", p.stdout))
        run_cmd(["./src/lua", "-e", "print(lfs_probe())"], env=env, cwd=root)
    elif proj == "multilib_c":
        p, _ = run_cmd(["make"], env=env, cwd=root)
        recomp = len(re.findall(r"gcc\s+.*?-c\s+", p.stdout))
        run_cmd(["./app_bin"], env=env, cwd=root)
    elif proj == "rust_ws":
        p, _ = run_cmd(["cargo", "build", "--offline"], env=env, cwd=root)
        recomp = len(re.findall(r"^\s*Compiling\s+", p.stderr, flags=re.MULTILINE))
        run_cmd(["./target/debug/app_cli"], env=env, cwd=root)
    return (time.perf_counter() - t0) * 1000.0, recomp


def cmd_setup_nodeB(args):
    _ensure_e2_bases_nodeB()
    # Start rsync daemon (:28740), git daemon (:29428), and tar TCP receiver (:29431)
    # Create PG DB lfs_m_e2
    pg_bin = BM_DIR / "pg17_env" / "bin"
    run_cmd([str(pg_bin / "dropdb"), "-h", "127.0.0.1", "-p", "25432", "-U", "benchuser", "--if-exists", "--force", "lfs_m_e2"])
    run_cmd([str(pg_bin / "createdb"), "-h", "127.0.0.1", "-p", "25432", "-U", "benchuser", "lfs_m_e2"])

    # Init LayerFS projects via proxy (:25444 loopback)
    lfs_b = E2_WORK / "lfs_home_B"
    shutil.rmtree(lfs_b, ignore_errors=True)
    lfs_b.mkdir(parents=True)
    env_b = make_env(lfs_b)
    lfs_json(env_b, ["home", "init"])
    lfs_json(env_b, ["store", "connect", "s", "postgres://127.0.0.1:25444/lfs_m_e2", "--user", "benchuser", "--password-stdin"], input_text="dummy\n")
    lfs_json(env_b, ["store", "attach", "s", "--machine", "linux-host"])

    for pkey, bname in [("lua_3mb", "base_lua_3mb"), ("multilib_c", "base_multilib_c"), ("rust_ws", "base_rust_ws"), ("rr200", "base_rr200")]:
        lfs_json(env_b, ["project", "init", f"s/{pkey}", str(E2_WORK / bname)])

    # Rsync slots & git bare repos
    slots = E2_WORK / "rsync_slots"
    shutil.rmtree(slots, ignore_errors=True)
    slots.mkdir(parents=True)
    pid_f = E2_WORK / "rsyncd_e2.pid"
    (E2_WORK / "rsyncd_e2.conf").write_text(
        f"port = 28740\naddress = 127.0.0.1\nuse chroot = false\n"
        f"pid file = {pid_f}\n"
        f"lock file = {E2_WORK / 'rsyncd_e2.lock'}\n"
        f"log file = {E2_WORK / 'rsyncd_e2.log'}\n\n"
        f"[slots]\n  path = {slots}\n  read only = false\n  list = true\n\n"
        f"[bases]\n  path = {E2_WORK}\n  read only = true\n  list = true\n",
        encoding="utf-8",
    )
    subprocess.run(["pkill", "-9", "-f", "rsyncd_e2.conf"], check=False)
    time.sleep(0.3)
    if pid_f.exists():
        pid_f.unlink(missing_ok=True)
    run_cmd(["rsync", "--daemon", f"--config={E2_WORK / 'rsyncd_e2.conf'}"])

    git_srv = E2_WORK / "git_srv"
    shutil.rmtree(git_srv, ignore_errors=True)
    git_srv.mkdir(parents=True)
    for pkey, bname in [("lua_3mb", "base_lua_3mb"), ("multilib_c", "base_multilib_c"), ("rust_ws", "base_rust_ws")]:
        repo = git_srv / f"{pkey}.git"
        tmp_w = E2_WORK / f"_git_tmp_{pkey}"
        shutil.rmtree(tmp_w, ignore_errors=True)
        shutil.copytree(E2_WORK / bname, tmp_w)
        # Ignore binaries for cold git clone (simulating source-only git)
        (tmp_w / ".gitignore").write_text("*.o\n*.a\napp_bin\nsrc/lua\nsrc/luac\ntarget/\n", encoding="utf-8")
        run_cmd(["git", "init", "-q"], cwd=tmp_w)
        run_cmd(["git", "config", "user.email", "a@b.c"], cwd=tmp_w)
        run_cmd(["git", "config", "user.name", "Agent"], cwd=tmp_w)
        run_cmd(["git", "add", "-A"], cwd=tmp_w)
        run_cmd(["git", "commit", "-q", "-m", "base"], cwd=tmp_w)
        run_cmd(["git", "clone", "--bare", "-q", str(tmp_w), str(repo)])
        shutil.rmtree(tmp_w)

    subprocess.run(["pkill", "-f", "29428"], check=False)
    subprocess.Popen(
        ["git", "daemon", "--listen=127.0.0.1", "--port=29428", "--export-all", "--enable=receive-pack", f"--base-path={git_srv}", str(git_srv)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    print(json.dumps({"ok": True}))


def cmd_setup_nodeA(args):
    E2_WORK.mkdir(parents=True, exist_ok=True)
    # Pull identical common-parent bases (exact bytes & mtimes) from Node B over 1 GbE LAN
    for bname in ["base_lua_3mb", "base_multilib_c", "base_rust_ws", "base_rr200"]:
        dst = E2_WORK / bname
        dst.mkdir(parents=True, exist_ok=True)
        run_cmd(["rsync", "-a", "--delete", "--port=28741", f"rsync://{NODE_B_IP}/bases/{bname}/", f"{dst}/"])

    lfs_a = E2_WORK / "lfs_home_A"
    shutil.rmtree(lfs_a, ignore_errors=True)
    lfs_a.mkdir(parents=True)
    env_a = make_env(lfs_a)
    lfs_json(env_a, ["home", "init"])
    lfs_json(env_a, ["store", "connect", "s", f"postgres://{NODE_B_IP}:25443/lfs_m_e2", "--user", "benchuser", "--password-stdin"], input_text="dummy\n")
    lfs_json(env_a, ["store", "attach", "s", "--machine", "linux-host"])
    print(json.dumps({"ok": True}))


def cmd_lfs_nodeA(args):
    env_a = make_env(E2_WORK / "lfs_home_A")
    proj = f"s/{args.proj}"
    t0 = time.perf_counter()
    lfs_json(env_a, ["branch", "fork", proj, args.branch, "main"])
    wname = f"wa_{args.branch}"
    m_ans, _ = lfs_json(env_a, ["workspace", "mount", proj, args.branch, "--host", "--name", wname, "--writeback"])
    try:
        _mutate_tree(args.proj, Path(m_ans["path"]), args.branches, args.val, args.large_edit)
        lfs_json(env_a, ["workspace", "commit", f"host:{wname}", "-m", "e2"])
    finally:
        lfs_json(env_a, ["workspace", "unmount", f"host:{wname}", "--discard"], check=False)
    print(json.dumps({"nodeA_ms": round((time.perf_counter() - t0) * 1000.0, 2)}))


def cmd_lfs_nodeB(args):
    env_b = make_env(E2_WORK / "lfs_home_B")
    proj = f"s/{args.proj}"
    wname = f"wb_{args.branch}"
    t0 = time.perf_counter()
    m_ans, mount_ms = lfs_json(env_b, ["workspace", "mount", proj, args.branch, "--host", "--name", wname, "--writeback"])
    try:
        build_ms, recomp = _build_verify(args.proj, Path(m_ans["path"]), env_b, args.read_pct)
        verified_ms = (time.perf_counter() - t0) * 1000.0
    finally:
        lfs_json(env_b, ["workspace", "unmount", f"host:{wname}", "--discard"], check=False)
    print(json.dumps({"mount_ms": round(mount_ms, 2), "build_ms": round(build_ms, 2), "handoff_to_verified_ms": round(verified_ms, 2), "recompiled_o": recomp}))


def cmd_rsync_prep_nodeB(args):
    base = E2_WORK / f"base_{args.proj}"
    slot = E2_WORK / "rsync_slots" / args.branch
    shutil.rmtree(slot, ignore_errors=True)
    if args.parent_state == "cold_target":
        slot.mkdir(parents=True)
    elif args.parent_state == "older_ancestor":
        shutil.copytree(base, slot)
        # Simulate 20 commits stale: mutate 20 files/blobs so rsync must re-transfer them
        rng = random.Random(99)
        extra = slot / "stale_20commits"
        extra.mkdir(exist_ok=True)
        for k in range(20):
            (extra / f"old_{k:02d}.dat").write_bytes(rng.randbytes(262144))
    else:  # exact_parent
        shutil.copytree(base, slot)
    print(json.dumps({"ok": True}))


def cmd_rsync_nodeA(args):
    base = E2_WORK / f"base_{args.proj}"
    wd = E2_WORK / f"rs_A_{args.branch}"
    shutil.rmtree(wd, ignore_errors=True)
    shutil.copytree(base, wd)
    t0 = time.perf_counter()
    _mutate_tree(args.proj, wd, args.branches, args.val, args.large_edit)
    if args.parent_state == "older_ancestor":
        extra = wd / "stale_20commits"
        extra.mkdir(exist_ok=True)
        rng = random.Random(199)
        for k in range(20):
            (extra / f"old_{k:02d}.dat").write_bytes(rng.randbytes(262144))
    edit_ms = (time.perf_counter() - t0) * 1000.0
    t_s = time.perf_counter()
    run_cmd(["rsync", "-a", "--delete", "--no-whole-file", "--port=28741", f"{wd}/", f"rsync://{NODE_B_IP}/slots/{args.branch}/"])
    sync_ms = (time.perf_counter() - t_s) * 1000.0
    shutil.rmtree(wd, ignore_errors=True)
    print(json.dumps({"nodeA_ms": round(edit_ms, 2), "rsync_ms": round(sync_ms, 2)}))


def cmd_rsync_build_nodeB(args):
    slot = E2_WORK / "rsync_slots" / args.branch
    env_b = make_env(E2_WORK / "lfs_home_B")
    build_ms, recomp = _build_verify(args.proj, slot, env_b, args.read_pct)
    shutil.rmtree(slot, ignore_errors=True)
    print(json.dumps({"build_ms": round(build_ms, 2), "recompiled_o": recomp}))


def cmd_tar_recv_nodeB(args):
    slot = E2_WORK / "tar_slots" / args.branch
    shutil.rmtree(slot, ignore_errors=True)
    slot.mkdir(parents=True)
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 29431))
    s.listen(1)
    print("READY", flush=True)
    c, _ = s.accept()
    t0 = time.perf_counter()
    p = subprocess.Popen(["tar", "-xf", "-", "-C", str(slot)], stdin=subprocess.PIPE)
    while True:
        d = c.recv(65536)
        if not d:
            break
        p.stdin.write(d)
    p.stdin.close()
    p.wait()
    c.close()
    s.close()
    env_b = make_env(E2_WORK / "lfs_home_B")
    build_ms, recomp = _build_verify(args.proj, slot, env_b, args.read_pct)
    tot_ms = (time.perf_counter() - t0) * 1000.0
    shutil.rmtree(slot, ignore_errors=True)
    print(json.dumps({"handoff_to_verified_ms": round(tot_ms, 2), "build_ms": round(build_ms, 2), "recompiled_o": recomp}))


def cmd_tar_send_nodeA(args):
    base = E2_WORK / f"base_{args.proj}"
    wd = E2_WORK / f"tar_A_{args.branch}"
    shutil.rmtree(wd, ignore_errors=True)
    shutil.copytree(base, wd)
    t0 = time.perf_counter()
    _mutate_tree(args.proj, wd, args.branches, args.val, args.large_edit)
    edit_ms = (time.perf_counter() - t0) * 1000.0
    s = socket.create_connection((NODE_B_IP, 29432), timeout=60)
    p = subprocess.Popen(["tar", "-cf", "-", "-C", str(wd), "."], stdout=subprocess.PIPE)
    while True:
        d = p.stdout.read(65536)
        if not d:
            break
        s.sendall(d)
    p.wait()
    s.close()
    shutil.rmtree(wd, ignore_errors=True)
    print(json.dumps({"nodeA_ms": round(edit_ms, 2)}))


def cmd_stay_on_A(args):
    base = E2_WORK / f"base_{args.proj}"
    wd = E2_WORK / f"stay_A_{args.branch}"
    shutil.rmtree(wd, ignore_errors=True)
    shutil.copytree(base, wd)
    env_a = make_env(E2_WORK / "lfs_home_A")
    t0 = time.perf_counter()
    _mutate_tree(args.proj, wd, args.branches, args.val, args.large_edit)
    build_ms, recomp = _build_verify(args.proj, wd, env_a, args.read_pct)
    tot_ms = (time.perf_counter() - t0) * 1000.0
    shutil.rmtree(wd, ignore_errors=True)
    print(json.dumps({"handoff_to_verified_ms": round(tot_ms, 2), "build_ms": round(build_ms, 2), "recompiled_o": recomp}))


def cmd_rpc_loop(args):
    """Persistent stdin/stdout JSON-line RPC loop over a single SSH connection."""
    import io
    import contextlib
    import sys
    import types
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        if line == "__QUIT__":
            break
        try:
            req = json.loads(line)
            cmd = req["cmd"]
            ns = types.SimpleNamespace(**req.get("args", {}))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                globals()[f"cmd_{cmd}"](ns)
            out_s = buf.getvalue().strip()
            last = out_s.splitlines()[-1] if out_s else "{}"
            print(json.dumps({"ok": True, "res": json.loads(last)}), flush=True)
        except Exception as e:
            print(json.dumps({"ok": False, "err": str(e)}), flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("start_proxy")
    sub.add_parser("rpc_loop")
    pc = sub.add_parser("proxy_ctl")
    pc.add_argument("action")
    pc.add_argument("--rtt-ms", type=float, default=None)
    sub.add_parser("setup_nodeB")
    sub.add_parser("setup_nodeA")
    for name in ["lfs_nodeA", "lfs_nodeB", "rsync_prep_nodeB", "rsync_nodeA", "rsync_build_nodeB", "tar_recv_nodeB", "tar_send_nodeA", "stay_on_A"]:
        sp = sub.add_parser(name)
        sp.add_argument("--proj", required=True)
        sp.add_argument("--branch", required=True)
        sp.add_argument("--branches", type=int, default=1)
        sp.add_argument("--val", type=int, default=5)
        sp.add_argument("--large-edit", action="store_true")
        sp.add_argument("--parent-state", default="exact_parent")
        sp.add_argument("--read-pct", type=int, default=0)
    args = ap.parse_args()
    globals()[f"cmd_{args.cmd}"](args)
