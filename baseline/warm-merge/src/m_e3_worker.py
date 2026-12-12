#!/usr/bin/env python3
"""
Master Plan E3 Worker (Node A & Node B):
- Prepares MultiLib-C (~34 MiB) & Rust/Cargo (~158 MiB) warm trees
- Runs negative stale-binary control
- Runs 8 deterministic warm-build & merge semantic cases on Node A (with PG 17 store on Node B)
- Runs cross-host incremental build + Clean Rebuild Oracle verification on Node B for C1a, C1b, C8
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

HOME = Path.home()
BM_DIR = HOME / "layerfs_baremetal"
CLI = str(BM_DIR / "bin" / "layerfs")
BASES = BM_DIR / "work" / "bases"
CARGO_BIN = str(HOME / ".cargo" / "bin")


def run_cmd(cmd, env=None, cwd=None, input_text=None, check=True, timeout=120):
    t0 = time.perf_counter()
    p = subprocess.run(
        cmd, env=env, cwd=cwd, input=input_text,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout,
    )
    dt_ms = (time.perf_counter() - t0) * 1000.0
    if check and p.returncode != 0:
        raise RuntimeError(
            f"Cmd failed ({p.returncode}): {cmd}\nSTDOUT: {p.stdout[:400]}\nSTDERR: {p.stderr[:400]}"
        )
    return p, dt_ms


def make_env(lfs_root: Path):
    env = os.environ.copy()
    env["LAYERFS_ROOT"] = str(lfs_root)
    env["CARGO_INCREMENTAL"] = "0"
    env["PATH"] = f"{BM_DIR / 'bin'}:{CARGO_BIN}:/usr/bin:/bin:/usr/sbin:/sbin:" + env.get("PATH", "")
    return env


def lfs_json(env, args, input_text=None, check=True):
    p, dt_ms = run_cmd([CLI, *args, "--json"], env=env, input_text=input_text, check=check)
    try:
        data = json.loads(p.stdout) if p.stdout.strip() else json.loads(p.stderr)
    except Exception:
        data = {"stdout": p.stdout, "stderr": p.stderr}
    return p.returncode, data, dt_ms


def ensure_multilib_c(dest: Path):
    if (dest / "app_bin").is_file() and (dest / "deps" / "common.h").is_file():
        return
    if dest.exists():
        shutil.rmtree(dest)
    (dest / "deps").mkdir(parents=True)
    (dest / "app").mkdir(parents=True)

    # Extract & build Lua 5.4.7 static lib if needed
    lua_tgz = BM_DIR / "work" / "lua-5.4.7.tar.gz"
    if not lua_tgz.is_file():
        raise RuntimeError(f"Missing {lua_tgz}")
    lua_tmp = BM_DIR / "work" / "_lua_tmp_build"
    if lua_tmp.exists():
        shutil.rmtree(lua_tmp)
    lua_tmp.mkdir(parents=True)
    run_cmd(["tar", "-xzf", str(lua_tgz), "-C", str(lua_tmp)])
    lua_src = lua_tmp / "lua-5.4.7"
    run_cmd(["make", "-j4", "linux"], cwd=lua_src)

    sq_dir = BM_DIR / "work" / "sqlite_amalg_3470200"
    if not (sq_dir / "sqlite3.c").is_file():
        sq_zip = BM_DIR / "work" / "sqlite-amalgamation-3470200.zip"
        sq_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(sq_zip, "r") as zf:
            for m in zf.namelist():
                bn = Path(m).name
                if bn in ("sqlite3.c", "sqlite3.h", "sqlite3ext.h"):
                    (sq_dir / bn).write_bytes(zf.read(m))

    shutil.copy2(sq_dir / "sqlite3.c", dest / "deps" / "sqlite3.c")
    shutil.copy2(sq_dir / "sqlite3.h", dest / "deps" / "sqlite3.h")
    for h in ["lua.h", "luaconf.h", "lualib.h", "lauxlib.h"]:
        shutil.copy2(lua_src / "src" / h, dest / "deps" / h)
    shutil.copy2(lua_src / "src" / "liblua.a", dest / "deps" / "liblua.a")
    shutil.rmtree(lua_tmp)

    # Compile libsqlite3.a (-O2 -g)
    run_cmd(["gcc", "-O2", "-g", "-c", "deps/sqlite3.c", "-o", "deps/sqlite3.o"], cwd=dest)
    run_cmd(["ar", "rcs", "deps/libsqlite3.a", "deps/sqlite3.o"], cwd=dest)
    (dest / "deps" / "sqlite3.o").unlink()

    (dest / "deps" / "common.h").write_text(
        "#ifndef COMMON_H\n#define COMMON_H\n#define COMMON_FACTOR 2\n#endif\n",
        encoding="utf-8",
    )
    (dest / "app" / "mod_1.c").write_text(
        '#include "common.h"\nint mlib_tag_1(void) { return 10 * COMMON_FACTOR; }\n',
        encoding="utf-8",
    )
    (dest / "app" / "mod_2.c").write_text(
        '#include "common.h"\nint mlib_tag_2(void) { return 10 * COMMON_FACTOR; }\n',
        encoding="utf-8",
    )
    (dest / "app" / "helper.c").write_text(
        '#include "common.h"\nint mlib_helper(void) { return 7; }\n',
        encoding="utf-8",
    )
    (dest / "app" / "main.c").write_text(
        r'''#include <stdio.h>
#include <zlib.h>
#include "common.h"
#include "sqlite3.h"
#include "lua.h"
#include "lauxlib.h"
#include "lualib.h"

extern int mlib_tag_1(void);
extern int mlib_tag_2(void);
#ifdef NO_HELPER
static int mlib_helper(void) { return 0; }
#else
extern int mlib_helper(void);
#endif

int main(void) {
    sqlite3 *db = NULL;
    sqlite3_open(":memory:", &db);
    sqlite3_exec(db, "CREATE TABLE t(x INT); INSERT INTO t VALUES(1);", NULL, NULL, NULL);
    sqlite3_close(db);
    lua_State *L = luaL_newstate();
    luaL_openlibs(L);
    luaL_dostring(L, "return 1+1");
    lua_close(L);
    int f = COMMON_FACTOR;
    int m1 = mlib_tag_1();
    int m2 = mlib_tag_2();
    int h = mlib_helper();
    char buf[128];
    snprintf(buf, sizeof(buf), "F%d_M1_%d_M2_%d_H_%d", f, m1, m2, h);
    uLong crc = crc32(0L, (const Bytef*)buf, (uInt)__builtin_strlen(buf));
    printf("OUT=%s_%08lx\n", buf, crc);
    return 0;
}
''',
        encoding="utf-8",
    )
    (dest / "Makefile").write_text(
        "CC = gcc\n"
        "CFLAGS = -O2 -Ideps\n"
        "SRCS = app/main.c app/mod_1.c app/mod_2.c app/helper.c\n"
        "OBJS = $(SRCS:.c=.o)\n\n"
        "all: app_bin\n\n"
        "app/%.o: app/%.c deps/common.h\n"
        "\t$(CC) $(CFLAGS) -c $< -o $@\n\n"
        "app_bin: $(OBJS) deps/libsqlite3.a deps/liblua.a\n"
        "\t$(CC) $(OBJS) deps/libsqlite3.a deps/liblua.a -lz -lm -ldl -lpthread -o app_bin\n\n"
        "clean:\n"
        "\trm -f $(OBJS) app_bin\n",
        encoding="utf-8",
    )
    (dest / "lock.json").write_text('{"ts": 100, "tag": "base"}\n', encoding="utf-8")
    (dest / ".lww").write_text("lock.json\n", encoding="utf-8")
    run_cmd(["make"], cwd=dest)


def count_rebuilt(proj: str, stdout: str, stderr: str) -> int:
    if proj == "multilib_c":
        return len(re.findall(r"gcc\s+.*?\s+-c\s+", stdout))
    else:
        return len(re.findall(r"^\s*Compiling\s+", stderr, flags=re.MULTILINE))


def run_build_and_probe(proj: str, cwd: Path, env: dict) -> tuple[int, str, float]:
    if proj == "multilib_c":
        p, dt = run_cmd(["make"], env=env, cwd=cwd)
        rebuilt = count_rebuilt(proj, p.stdout, p.stderr)
        out_p, _ = run_cmd(["./app_bin"], env=env, cwd=cwd)
        return rebuilt, out_p.stdout.strip(), dt
    else:
        p, dt = run_cmd(["cargo", "build", "--offline"], env=env, cwd=cwd)
        rebuilt = count_rebuilt(proj, p.stdout, p.stderr)
        out_p, _ = run_cmd(["./target/debug/app_cli"], env=env, cwd=cwd)
        return rebuilt, out_p.stdout.strip(), dt


def clean_oracle(proj: str, src_dir: Path, tmp_dir: Path, env: dict) -> str:
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    shutil.copytree(src_dir, tmp_dir, symlinks=True)
    if proj == "multilib_c":
        run_cmd(["make", "clean"], env=env, cwd=tmp_dir)
        run_cmd(["make"], env=env, cwd=tmp_dir)
        p, _ = run_cmd(["./app_bin"], env=env, cwd=tmp_dir)
        out = p.stdout.strip()
    else:
        tgt = tmp_dir / "target"
        if tgt.exists():
            shutil.rmtree(tgt)
        run_cmd(["cargo", "build", "--offline"], env=env, cwd=tmp_dir)
        p, _ = run_cmd(["./target/debug/app_cli"], env=env, cwd=tmp_dir)
        out = p.stdout.strip()
    shutil.rmtree(tmp_dir)
    return out


def cmd_prep_bases(args):
    BASES.mkdir(parents=True, exist_ok=True)
    ml = BASES / "multilib_c"
    ensure_multilib_c(ml)
    p_ml, _ = run_cmd(["./app_bin"], cwd=ml)
    rw = BASES / "rust_ws"
    if rw.is_dir() and not (rw / ".lww").is_file():
        (rw / ".lww").write_text("lock.json\n", encoding="utf-8")
    res = {"multilib_c_out": p_ml.stdout.strip(), "rust_ws_exists": rw.is_dir()}
    if rw.is_dir():
        p_rw, _ = run_cmd(["./target/debug/app_cli"], cwd=rw)
        res["rust_ws_out"] = p_rw.stdout.strip()
    print(json.dumps(res))


def cmd_neg_control(args):
    work = BM_DIR / "work" / "e3_neg_ctrl"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    res = {}
    for proj in ["multilib_c", "rust_ws"]:
        d = work / proj
        shutil.copytree(BASES / proj, d, symlinks=True)
        if proj == "multilib_c":
            old_out = run_cmd(["./app_bin"], cwd=d)[0].stdout.strip()
            ch = d / "deps" / "common.h"
            ch.write_text(ch.read_text().replace("COMMON_FACTOR 2", "COMMON_FACTOR 3"))
            stale_out = run_cmd(["./app_bin"], cwd=d)[0].stdout.strip()
            run_cmd(["make", "clean"], cwd=d)
            run_cmd(["make"], cwd=d)
            fresh_out = run_cmd(["./app_bin"], cwd=d)[0].stdout.strip()
        else:
            old_out = run_cmd(["./target/debug/app_cli"], cwd=d)[0].stdout.strip()
            cl = d / "crates" / "common_defs" / "src" / "lib.rs"
            cl.write_text(cl.read_text().replace("COMMON_FACTOR: i32 = 2", "COMMON_FACTOR: i32 = 3"))
            stale_out = run_cmd(["./target/debug/app_cli"], cwd=d)[0].stdout.strip()
            shutil.rmtree(d / "target")
            env = make_env(work)
            run_cmd(["cargo", "build", "--offline"], env=env, cwd=d)
            fresh_out = run_cmd(["./target/debug/app_cli"], cwd=d)[0].stdout.strip()
        caught = (stale_out == old_out) and (fresh_out != old_out) and ("F3_" in fresh_out)
        res[proj] = {"old": old_out, "stale_no_rebuild": stale_out, "fresh": fresh_out, "caught": caught}
    shutil.rmtree(work)
    print(json.dumps(res))


def _apply_edit(proj: str, root: Path, kind: str):
    if proj == "multilib_c":
        if kind == "header_f3":
            p = root / "deps" / "common.h"
            p.write_text(p.read_text().replace("COMMON_FACTOR 2", "COMMON_FACTOR 3"))
        elif kind == "mod1_30":
            p = root / "app" / "mod_1.c"
            p.write_text(p.read_text().replace("10 * COMMON_FACTOR", "30 * COMMON_FACTOR"))
        elif kind == "mod2_25":
            p = root / "app" / "mod_2.c"
            p.write_text(p.read_text().replace("10 * COMMON_FACTOR", "25 * COMMON_FACTOR"))
        elif kind == "mod1_confA":
            p = root / "app" / "mod_1.c"
            p.write_text(p.read_text().replace("10 * COMMON_FACTOR", "11 * COMMON_FACTOR"))
        elif kind == "mod1_confB":
            p = root / "app" / "mod_1.c"
            p.write_text(p.read_text().replace("10 * COMMON_FACTOR", "12 * COMMON_FACTOR"))
        elif kind == "delete_helper":
            (root / "app" / "helper.c").unlink()
            for stale_o in [root / "app" / "helper.o"]:
                if stale_o.exists():
                    stale_o.unlink()
            mk = root / "Makefile"
            mk.write_text(mk.read_text().replace(" app/helper.c", ""))
            mc = root / "app" / "main.c"
            mc.write_text("#define NO_HELPER 1\n" + mc.read_text())
        elif kind == "rename_mod1":
            (root / "app" / "mod_1.c").rename(root / "app" / "mod_1_v2.c")
            if (root / "app" / "mod_1.o").exists():
                (root / "app" / "mod_1.o").unlink()
            p = root / "app" / "mod_1_v2.c"
            p.write_text(p.read_text().replace("10 * COMMON_FACTOR", "40 * COMMON_FACTOR"))
            mk = root / "Makefile"
            mk.write_text(mk.read_text().replace("app/mod_1.c", "app/mod_1_v2.c"))
    else:
        if kind == "header_f3":
            p = root / "crates" / "common_defs" / "src" / "lib.rs"
            p.write_text(p.read_text().replace("COMMON_FACTOR: i32 = 2", "COMMON_FACTOR: i32 = 3"))
        elif kind == "mod1_30":
            p = root / "crates" / "mod_1" / "src" / "lib.rs"
            p.write_text(p.read_text().replace("scale(10)", "scale(30)"))
        elif kind == "mod2_25":
            p = root / "crates" / "mod_2" / "src" / "lib.rs"
            p.write_text(p.read_text().replace("scale(10)", "scale(25)"))
        elif kind == "mod1_confA":
            p = root / "crates" / "mod_1" / "src" / "lib.rs"
            p.write_text(p.read_text().replace("scale(10)", "scale(11)"))
        elif kind == "mod1_confB":
            p = root / "crates" / "mod_1" / "src" / "lib.rs"
            p.write_text(p.read_text().replace("scale(10)", "scale(12)"))
        elif kind == "delete_helper":
            shutil.rmtree(root / "crates" / "helper_mod")
            ct = root / "Cargo.toml"
            ct.write_text(ct.read_text().replace('  "crates/helper_mod",\n', ""))
            ac = root / "crates" / "app_cli" / "Cargo.toml"
            ac.write_text(ac.read_text().replace('helper_mod = { path = "../helper_mod" }\n', ""))
            am = root / "crates" / "app_cli" / "src" / "main.rs"
            am.write_text(am.read_text().replace("helper_mod::helper_val()", "0"))
        elif kind == "rename_mod1":
            (root / "crates" / "mod_1" / "src" / "lib.rs").rename(root / "crates" / "mod_1" / "src" / "lib_v2.rs")
            (root / "crates" / "mod_1" / "src" / "lib_v2.rs").write_text(
                (root / "crates" / "mod_1" / "src" / "lib_v2.rs").read_text().replace("scale(10)", "scale(40)")
            )
            mc = root / "crates" / "mod_1" / "Cargo.toml"
            mc.write_text(mc.read_text() + '\n[lib]\npath = "src/lib_v2.rs"\n')


def _mount_commit(env, proj_spec, branch, wname: str, msg: str, fn):
    m_ans = lfs_json(env, ["workspace", "mount", proj_spec, branch, "--host", "--name", wname, "--writeback"])[1]
    mount_dir = Path(m_ans["path"])
    try:
        res = fn(mount_dir)
        lfs_json(env, ["workspace", "commit", f"host:{wname}", "-m", msg])
        return res
    finally:
        lfs_json(env, ["workspace", "unmount", f"host:{wname}"], check=False)


def _mount_build_verify(env, proj: str, proj_spec: str, branch: str, wname: str, oracle_tmp: Path, cross_host: bool, should_rebuild: int) -> dict:
    m_ans = lfs_json(env, ["workspace", "mount", proj_spec, branch, "--host", "--name", wname, "--writeback"])[1]
    mount_dir = Path(m_ans["path"])
    try:
        rebuilt, out, build_ms = run_build_and_probe(proj, mount_dir, env)
        oracle_out = clean_oracle(proj, mount_dir, oracle_tmp, env)
        passed = (out == oracle_out) and (rebuilt >= should_rebuild)
        stale_accepted = 1 if (out != oracle_out) else 0
        return {
            "passed": passed,
            "out": out,
            "oracle_out": oracle_out,
            "should_rebuild": should_rebuild,
            "actual_rebuilt": rebuilt,
            "stale_accepted": stale_accepted,
            "build_ms": round(build_ms, 2),
            "cross_host": cross_host,
        }
    finally:
        lfs_json(env, ["workspace", "unmount", f"host:{wname}"], check=False)


def _safe_rmtree(p: Path):
    if p.exists():
        for m in p.rglob("*"):
            if m.is_dir() and (m.name.startswith("m_") or m.name.startswith("v_") or m.name == "mount"):
                subprocess.run(["fusermount3", "-uz", str(m)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(p, ignore_errors=True)


def cmd_run_nodeA(args):
    proj = args.proj
    rep = args.rep
    pg_url = args.pg_url
    work = BM_DIR / "work" / f"e3_{proj}_r{rep}_{int(time.time())}"
    _safe_rmtree(work)
    work.mkdir(parents=True)
    env = make_env(work / "home")
    lfs_json(env, ["home", "init"])
    store_name = f"s_{proj}_{rep}"
    lfs_json(env, ["store", "connect", store_name, pg_url, "--user", "benchuser", "--password-stdin"], input_text="layerfs_bm_pass\n")
    lfs_json(env, ["store", "attach", store_name, "--machine", "linux-host"])

    src_copy = work / "src_init"
    shutil.copytree(BASES / proj, src_copy, symlinks=True)
    p_name = f"{store_name}/p_{proj}_{rep}"
    lfs_json(env, ["project", "init", p_name, str(src_copy)])
    shutil.rmtree(src_copy)

    cases = {}
    # Object count expectations:
    # multilib_c: common.h touches 4 .c files -> 4; single mod_1/mod_2 -> 1 (+main if deleted/renamed); full/hist -> 0 if already warm
    # rust_ws: common_defs touches 4 crates -> 4; single mod_1/mod_2 -> 2 (mod + app_cli)
    hdr_objs = 4
    single_objs = 1 if proj == "multilib_c" else 2
    two_objs = 2 if proj == "multilib_c" else 3

    # --- Setup C1a (A <- B) and C1b (B <- A) for Node B cross-host verify ---
    for tag, merge_into_a in [("c1a", True), ("c1b", False)]:
        ba = f"{tag}_a_r{rep}"
        bb = f"{tag}_b_r{rep}"
        lfs_json(env, ["branch", "fork", p_name, ba, "main"])
        lfs_json(env, ["branch", "fork", p_name, bb, "main"])
        _mount_commit(env, p_name, ba, f"m_{ba}", "edit header", lambda md: _apply_edit(proj, md, "header_f3"))
        time.sleep(0.08)

        def build_stale_b(md):
            _apply_edit(proj, md, "mod2_25")
            run_build_and_probe(proj, md, env)

        _mount_commit(env, p_name, bb, f"m_{bb}", "edit mod2 & build stale", build_stale_b)
        if merge_into_a:
            lfs_json(env, ["branch", "merge", p_name, ba, bb])
        else:
            lfs_json(env, ["branch", "merge", p_name, bb, ba])

    # --- C2: Disjoint 3-way merge ---
    lfs_json(env, ["branch", "fork", p_name, "c2_a", "main"])
    lfs_json(env, ["branch", "fork", p_name, "c2_b", "main"])
    _mount_commit(env, p_name, "c2_a", "m_c2_a", "edit mod1", lambda md: _apply_edit(proj, md, "mod1_30"))
    _mount_commit(env, p_name, "c2_b", "m_c2_b", "edit mod2", lambda md: _apply_edit(proj, md, "mod2_25"))
    lfs_json(env, ["branch", "merge", p_name, "c2_a", "c2_b"])
    cases["C2_disjoint_threeway"] = _mount_build_verify(env, proj, p_name, "c2_a", "v_c2", work / "o_c2", False, two_objs)

    # --- C3: Same-line conflict atomic refusal ---
    lfs_json(env, ["branch", "fork", p_name, "c3_a", "main"])
    lfs_json(env, ["branch", "fork", p_name, "c3_b", "main"])
    _mount_commit(env, p_name, "c3_a", "m_c3_a", "conf A", lambda md: _apply_edit(proj, md, "mod1_confA"))
    _mount_commit(env, p_name, "c3_b", "m_c3_b", "conf B", lambda md: _apply_edit(proj, md, "mod1_confB"))
    _, br_before, _ = lfs_json(env, ["branch", "get", p_name, "c3_a"])
    h_before = br_before.get("commit") or br_before.get("head") or br_before.get("head_commit_id")
    rc_conf, _, _ = lfs_json(env, ["branch", "merge", p_name, "c3_a", "c3_b"], check=False)
    _, br_after, _ = lfs_json(env, ["branch", "get", p_name, "c3_a"])
    h_after = br_after.get("commit") or br_after.get("head") or br_after.get("head_commit_id")
    c3_ok = (rc_conf != 0 and bool(h_before) and h_before == h_after)
    cases["C3_same_line_conflict"] = {
        "passed": c3_ok,
        "rc": rc_conf,
        "head_preserved": (h_before == h_after),
        "should_rebuild": 0,
        "actual_rebuilt": 0,
        "stale_accepted": 0,
        "build_ms": 0.0,
        "cross_host": False,
    }

    # --- C4: File delete & rebuild ---
    lfs_json(env, ["branch", "fork", p_name, "c4_a", "main"])
    lfs_json(env, ["branch", "fork", p_name, "c4_b", "main"])
    _mount_commit(env, p_name, "c4_a", "m_c4_a", "delete helper", lambda md: _apply_edit(proj, md, "delete_helper"))
    _mount_commit(env, p_name, "c4_b", "m_c4_b", "edit mod2", lambda md: _apply_edit(proj, md, "mod2_25"))
    lfs_json(env, ["branch", "merge", p_name, "c4_a", "c4_b"])
    cases["C4_delete_and_rebuild"] = _mount_build_verify(env, proj, p_name, "c4_a", "v_c4", work / "o_c4", False, 2)

    # --- C5: Cross-path rename + edit merge ---
    lfs_json(env, ["branch", "fork", p_name, "c5_a", "main"])
    lfs_json(env, ["branch", "fork", p_name, "c5_b", "main"])
    _mount_commit(env, p_name, "c5_a", "m_c5_a", "rename mod1", lambda md: _apply_edit(proj, md, "rename_mod1"))
    _mount_commit(env, p_name, "c5_b", "m_c5_b", "edit mod2", lambda md: _apply_edit(proj, md, "mod2_25"))
    lfs_json(env, ["branch", "merge", p_name, "c5_a", "c5_b"])
    cases["C5_cross_path_rename"] = _mount_build_verify(env, proj, p_name, "c5_a", "v_c5", work / "o_c5", False, two_objs)

    # --- C6: /.lww derived artifact policy ---
    lfs_json(env, ["branch", "fork", p_name, "c6_a", "main"])
    lfs_json(env, ["branch", "fork", p_name, "c6_b", "main"])
    run_cmd([CLI, "file", "write", p_name, "c6_a", "/lock.json", "-m", "lww1", "--json"], env=env, input_text='{"ts": 201, "tag": "a"}\n')
    time.sleep(1.1)
    run_cmd([CLI, "file", "write", p_name, "c6_b", "/lock.json", "-m", "lww2", "--json"], env=env, input_text='{"ts": 202, "tag": "b"}\n')
    rc_lww, _, _ = lfs_json(env, ["branch", "merge", p_name, "c6_a", "c6_b"], check=False)
    _, r_lww, _ = lfs_json(env, ["file", "read", p_name, "c6_a", "/lock.json"])
    lww_ok = (rc_lww == 0 and '"ts": 202' in (r_lww.get("text") or ""))
    cases["C6_lww_derived"] = {
        "passed": lww_ok,
        "should_rebuild": 0,
        "actual_rebuilt": 0,
        "stale_accepted": 0,
        "build_ms": 0.0,
        "cross_host": False,
    }

    # --- C7: Historical checkout 50 commits back ---
    lfs_json(env, ["branch", "fork", p_name, "c7_hist", "main"])
    _, c7_b0, _ = lfs_json(env, ["branch", "get", p_name, "c7_hist"])
    c0_id = c7_b0.get("commit") or c7_b0.get("head") or c7_b0.get("head_commit_id")
    assert c0_id, f"Missing commit id: {c7_b0}"
    for k in range(50):
        run_cmd([CLI, "file", "write", p_name, "c7_hist", "/lock.json", "-m", f"h{k}", "--json"], env=env, input_text=f'{{"ts": {300+k}}}\n')
    lfs_json(env, ["branch", "fork", p_name, "c7_back", "--at", c0_id])
    cases["C7_hist_checkout_50"] = _mount_build_verify(env, proj, p_name, "c7_back", "v_c7", work / "o_c7", False, 0)

    # --- C8: Setup cross-host clock skew (target .o/.rlib mtime +3s future) for Node B verify ---
    c8_a = f"c8_a_r{rep}"
    c8_b = f"c8_b_r{rep}"
    lfs_json(env, ["branch", "fork", p_name, c8_a, "main"])
    lfs_json(env, ["branch", "fork", p_name, c8_b, "main"])
    _mount_commit(env, p_name, c8_a, f"m_{c8_a}", "edit header", lambda md: _apply_edit(proj, md, "header_f3"))

    def build_skew_b(md):
        _apply_edit(proj, md, "mod2_25")
        run_build_and_probe(proj, md, env)
        fut = time.time() + 3.0
        for p in md.rglob("*.o" if proj == "multilib_c" else "*.rlib"):
            try:
                os.utime(p, (fut, fut))
            except Exception:
                pass

    _mount_commit(env, p_name, c8_b, f"m_{c8_b}", "skewed build", build_skew_b)
    lfs_json(env, ["branch", "merge", p_name, c8_a, c8_b])

    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps({"proj": proj, "rep": rep, "cases": cases}))


def cmd_verify_nodeB(args):
    proj = args.proj
    rep = args.rep
    pg_url = args.pg_url
    work = BM_DIR / "work" / f"e3_b_{proj}_r{rep}_{int(time.time())}"
    _safe_rmtree(work)
    work.mkdir(parents=True)
    env = make_env(work / "home")
    lfs_json(env, ["home", "init"])
    store_name = f"s_{proj}_{rep}"
    lfs_json(env, ["store", "connect", store_name, pg_url, "--user", "benchuser", "--password-stdin"], input_text="layerfs_bm_pass\n")
    lfs_json(env, ["store", "attach", store_name, "--machine", "linux-host"])

    p_name = f"{store_name}/p_{proj}_{rep}"
    hdr_objs = 4
    cases = {
        "C1a_header_stale_A_merge_B": _mount_build_verify(env, proj, p_name, f"c1a_a_r{rep}", "v_c1a", work / "o_c1a", True, hdr_objs),
        "C1b_header_stale_B_merge_A": _mount_build_verify(env, proj, p_name, f"c1b_b_r{rep}", "v_c1b", work / "o_c1b", True, hdr_objs),
        "C8_cross_host_clock_skew": _mount_build_verify(env, proj, p_name, f"c8_a_r{rep}", "v_c8", work / "o_c8", True, hdr_objs),
    }
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps({"proj": proj, "rep": rep, "cases": cases}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prep_bases")
    sub.add_parser("neg_control")
    p_a = sub.add_parser("run_nodeA")
    p_a.add_argument("--proj", required=True)
    p_a.add_argument("--rep", type=int, required=True)
    p_a.add_argument("--pg-url", required=True)
    p_b = sub.add_parser("verify_nodeB")
    p_b.add_argument("--proj", required=True)
    p_b.add_argument("--rep", type=int, required=True)
    p_b.add_argument("--pg-url", required=True)
    args = ap.parse_args()
    globals()[f"cmd_{args.cmd}"](args)
