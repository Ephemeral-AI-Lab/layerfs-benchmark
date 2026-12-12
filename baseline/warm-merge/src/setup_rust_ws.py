#!/usr/bin/env python3
import os
import shutil
import subprocess
from pathlib import Path

BASE = Path.home() / "layerfs_baremetal" / "work" / "bases" / "rust_ws"
if BASE.exists():
    shutil.rmtree(BASE)
BASE.mkdir(parents=True)

(BASE / "Cargo.toml").write_text(
    """[workspace]
resolver = "2"
members = [
  "crates/common_defs",
  "crates/mod_1",
  "crates/mod_2",
  "crates/helper_mod",
  "crates/app_cli",
]

[workspace.dependencies]
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
blake3 = "1.5"
crc32fast = "1.4"
""",
    encoding="utf-8",
)


def mk_crate(name, cargo_toml, lib_or_main, code):
    d = BASE / "crates" / name / "src"
    d.mkdir(parents=True, exist_ok=True)
    (BASE / "crates" / name / "Cargo.toml").write_text(cargo_toml, encoding="utf-8")
    (d / lib_or_main).write_text(code, encoding="utf-8")


mk_crate(
    "common_defs",
    """[package]
name = "common_defs"
version = "0.1.0"
edition = "2021"
""",
    "lib.rs",
    """pub const COMMON_FACTOR: i32 = 2;
pub fn scale(x: i32) -> i32 { x * COMMON_FACTOR }
""",
)

mk_crate(
    "mod_1",
    """[package]
name = "mod_1"
version = "0.1.0"
edition = "2021"

[dependencies]
common_defs = { path = "../common_defs" }
blake3 = { workspace = true }
""",
    "lib.rs",
    """pub fn tag_1() -> i32 { common_defs::scale(10) }
pub fn digest_1() -> String { blake3::hash(format!("m1:{}", tag_1()).as_bytes()).to_hex().to_string() }
""",
)

mk_crate(
    "mod_2",
    """[package]
name = "mod_2"
version = "0.1.0"
edition = "2021"

[dependencies]
common_defs = { path = "../common_defs" }
crc32fast = { workspace = true }
""",
    "lib.rs",
    """pub fn tag_2() -> i32 { common_defs::scale(10) }
pub fn crc_2() -> u32 { crc32fast::hash(format!("m2:{}", tag_2()).as_bytes()) }
""",
)

mk_crate(
    "helper_mod",
    """[package]
name = "helper_mod"
version = "0.1.0"
edition = "2021"
""",
    "lib.rs",
    """pub fn helper_val() -> i32 { 7 }
""",
)

mk_crate(
    "app_cli",
    """[package]
name = "app_cli"
version = "0.1.0"
edition = "2021"

[dependencies]
common_defs = { path = "../common_defs" }
mod_1 = { path = "../mod_1" }
mod_2 = { path = "../mod_2" }
helper_mod = { path = "../helper_mod" }
serde = { workspace = true }
serde_json = { workspace = true }
""",
    "main.rs",
    """use serde::Serialize;

#[derive(Serialize)]
struct Probe {
    factor: i32,
    m1: i32,
    m2: i32,
    h: i32,
    d1: String,
    c2: u32,
}

pub fn run_probe() -> String {
    let p = Probe {
        factor: common_defs::COMMON_FACTOR,
        m1: mod_1::tag_1(),
        m2: mod_2::tag_2(),
        h: helper_mod::helper_val(),
        d1: mod_1::digest_1()[..8].to_string(),
        c2: mod_2::crc_2(),
    };
    format!("OUT=F{}_M1_{}_M2_{}_H_{}_{}", p.factor, p.m1, p.m2, p.h, serde_json::to_string(&p).unwrap())
}

fn main() {
    println!("{}", run_probe());
}

#[cfg(test)]
mod tests {
    #[test]
    fn test_probe() {
        let s = super::run_probe();
        assert!(s.starts_with("OUT=F"));
        println!("{}", s);
    }
}
""",
)

(BASE / "lock.json").write_text('{"ts": 100, "tag": "base"}\n', encoding="utf-8")

env = os.environ.copy()
env["PATH"] = f"{Path.home() / '.cargo' / 'bin'}:" + env.get("PATH", "")
env["CARGO_INCREMENTAL"] = "0"

subprocess.run(["cargo", "vendor", "vendor"], cwd=BASE, env=env, check=True)
(BASE / ".cargo").mkdir(exist_ok=True)
(BASE / ".cargo" / "config.toml").write_text(
    """[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
""",
    encoding="utf-8",
)

subprocess.run(["cargo", "test", "--offline"], cwd=BASE, env=env, check=True)
out = subprocess.check_output(["./target/debug/app_cli"], cwd=BASE, text=True).strip()
print("BUILT_OK:", out)
du = subprocess.check_output(["du", "-sh", str(BASE)], text=True).strip()
print("SIZE:", du)
