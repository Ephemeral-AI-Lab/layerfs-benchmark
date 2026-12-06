"""Deterministic inputs for comparision/deltabox/storage and comparision/deltabox/speed.

Every input is built once per run under `<work>/inputs/` before any arm runs,
and every arm reads the same files. Generators come from `shared/` where the
fs-storage suites already define them; the M03 text corpus is copied verbatim
from `fs-storage/deltas/src/run.py` (that module is a runner, not a library).
"""

from __future__ import annotations

import os
from pathlib import Path
import random
import shutil

from shared.src.generators import (
    ALT_IV_HEX,
    ALT_KEY_HEX,
    BIG_IV_HEX,
    BIG_KEY_HEX,
    PATCH_IV_HEX,
    PATCH_KEY_HEX,
    generate_openssl_random_file,
    generate_tiny_files_tree,
)

MIB = 1024 * 1024
S1_NODE_MODULES = Path("/opt/data/s1/node_modules")
CLICK = Path("/opt/data/click")


def text_corpus(seed: int = 1) -> list[list[str]]:
    """M03: 100 text files of 16-64 KiB each (copied from fs-storage/deltas)."""
    rng = random.Random(seed)
    files_lines: list[list[str]] = []
    for f_idx in range(100):
        target = rng.randint(16 * 1024, 64 * 1024)
        lines: list[str] = []
        total = 0
        ln = 0
        while total < target:
            line = f"file_{f_idx:03d}_line_{ln:05d} = value_{(f_idx * 97 + ln * 13) % 100000:05d} # deterministic corpus text"
            lines.append(line)
            total += len(line) + 1
            ln += 1
        files_lines.append(lines)
    return files_lines


def mutate_1pct_versions(initial: list[list[str]], steps: int = 20, seed: int = 1) -> list[list[str]]:
    """M03: each step changes 1% of the lines of all 100 files (copied from fs-storage/deltas)."""
    rng = random.Random(seed + 100)
    cur = [list(lines) for lines in initial]
    versions: list[list[str]] = []
    for step in range(1, steps + 1):
        texts: list[str] = []
        for lines in cur:
            n_change = max(1, len(lines) // 100)
            for idx in rng.sample(range(len(lines)), n_change):
                lines[idx] = f"{lines[idx].split(' @v')[0]} @v{step}"
            texts.append("\n".join(lines) + "\n")
        versions.append(texts)
    return versions


def _write_text_version(folder: Path, texts: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for i, text in enumerate(texts):
        (folder / f"f{i:03d}.txt").write_text(text, encoding="utf-8")


def _repeat_to_size(chunks: list[bytes], target: int) -> bytes:
    buf = bytearray()
    idx = 0
    while len(buf) < target:
        buf.extend(chunks[idx % len(chunks)])
        idx += 1
    return bytes(buf[:target])


def _collect(root: Path, exts: tuple[str, ...], max_bytes: int = 8 * MIB) -> list[bytes]:
    """Like fs-storage/compression's collector, with sorted folders for a stable order."""
    out: list[bytes] = []
    acc = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            if fn.endswith(exts) and p.is_file() and not p.is_symlink():
                data = p.read_bytes()
                if data:
                    out.append(data)
                    acc += len(data)
                    if acc >= max_bytes:
                        return out
    if not out:
        raise RuntimeError(f"no {exts} files under {root}")
    return out


def build_inputs(root: Path, *, speed: bool) -> dict[str, Path]:
    """Build every input once; return named paths. Nothing here is timed."""
    root.mkdir(parents=True, exist_ok=True)
    p: dict[str, Path] = {}

    # T1 (M02): 50 files x 1,000,000 B of random bytes.
    p["t1_base"] = root / "t1-base"
    for i in range(50):
        generate_openssl_random_file(
            p["t1_base"] / "base" / f"chunk_{i:02d}.bin", 1_000_000, key_hex=f"{i + 1:032x}", iv_hex=f"{(i + 1) * 7:032x}"
        )

    # T3 (M03): version 0 and 20 versions, each a full 100-file folder.
    initial = text_corpus()
    _write_text_version(root / "t3" / "v00", ["\n".join(lines) + "\n" for lines in initial])
    for step, texts in enumerate(mutate_1pct_versions(initial), start=1):
        _write_text_version(root / "t3" / f"v{step:02d}", texts)
    p["t3"] = root / "t3"
    p["t3_v00"] = root / "t3" / "v00"

    # T4: one 32 MiB random file and a 64 KiB patch stream (16 x 4 KiB).
    p["t4_base"] = root / "t4-base"
    generate_openssl_random_file(p["t4_base"] / "big.bin", 32 * MIB, key_hex=BIG_KEY_HEX, iv_hex=BIG_IV_HEX)
    p["t4_patch"] = root / "t4-patch.bin"
    generate_openssl_random_file(p["t4_patch"], 16 * 4096, key_hex=PATCH_KEY_HEX, iv_hex=PATCH_IV_HEX)

    # T5 (M10 subset): ~32 MiB each of Python source, JSON and random bytes.
    p["t5"] = root / "t5"
    p["t5"].mkdir(exist_ok=True)
    (p["t5"] / "01_source_click.py").write_bytes(_repeat_to_size(_collect(CLICK, (".py",)), 32 * MIB))
    (p["t5"] / "02_s1_data.json").write_bytes(_repeat_to_size(_collect(S1_NODE_MODULES, (".json",)), 32 * MIB))
    generate_openssl_random_file(p["t5"] / "03_random.bin", 32 * MIB, key_hex=ALT_KEY_HEX, iv_hex=ALT_IV_HEX)

    p["s1"] = S1_NODE_MODULES

    if speed:
        # P1: the #219 tiny-files tree, 1,000 files.
        p["p1_tree"] = generate_tiny_files_tree(root / "p1-tree", 1_000)
        # P5: the #219 tiny-files tree, 100,000 files, as one Git commit.
        p["p5_repo"] = generate_tiny_files_tree(root / "p5-repo", 100_000, git_init=True)
    return p


def copy_tree(src: Path, dst: Path) -> None:
    """Setup copy (not timed): contents of src into dst, keeping modes and times."""
    dst.mkdir(parents=True, exist_ok=True)
    for entry in src.iterdir():
        target = dst / entry.name
        if entry.is_dir() and not entry.is_symlink():
            shutil.copytree(entry, target, symlinks=True)
        else:
            shutil.copy2(entry, target, follow_symlinks=False)
