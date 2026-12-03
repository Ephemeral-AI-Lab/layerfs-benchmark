#!/usr/bin/env python3
"""Runner entry point for `fs-storage/compression` (#221)."""

from __future__ import annotations

import argparse
from datetime import date
import io
import json
import os
from pathlib import Path
import random
import sqlite3
import sys
import tempfile
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from shared.src.cli import LayerFSCLI, capture_host_metrics
from shared.src.generators import (
    ALT_IV_HEX,
    ALT_KEY_HEX,
    BIG_IV_HEX,
    BIG_KEY_HEX,
    WholeFileUniqueTracker,
    generate_openssl_random_file,
)
from shared.src.report import fmt_mb, render_storage_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup, ResourceTracker, make_row_names
from shared.src.runner import (
    StorageCommitEntry,
    StorageRowResult,
    compute_storage_headline,
    probe_commits_detail,
    probe_store_stats,
)
from shared.src.store import StoreBackend, add_store_arg, format_run_command, resolve_store_context


def _repeat_to_size(chunks: list[bytes], target: int) -> bytes:
    if not chunks:
        return b"placeholder\n" * (target // 12 + 1)
    buf = bytearray()
    idx = 0
    while len(buf) < target:
        buf.extend(chunks[idx % len(chunks)])
        idx += 1
    return bytes(buf[:target])


def _collect_ext_bytes(root: Path, exts: tuple[str, ...], max_bytes: int = 8 * 1024 * 1024) -> list[bytes]:
    out: list[bytes] = []
    acc = 0
    for dirpath, _, filenames in os.walk(root):
        for fn in sorted(filenames):
            if any(fn.endswith(e) for e in exts):
                p = Path(dirpath) / fn
                if p.is_file() and not p.is_symlink():
                    data = p.read_bytes()
                    if data:
                        out.append(data)
                        acc += len(data)
                        if acc >= max_bytes:
                            return out
    return out


def _generate_text_bytes(target: int, seed: int = 1) -> bytes:
    rng = random.Random(seed)
    words = [
        "layerfs", "store", "commit", "branch", "workspace", "chunk", "delta",
        "zstd", "sqlite", "sandbox", "mount", "exec", "unmount", "history",
        "index", "manifest", "content", "metadata", "storage", "compact",
    ]
    buf = bytearray()
    line_no = 0
    while len(buf) < target:
        sent = " ".join(rng.choices(words, k=12))
        buf.extend(f"[{line_no:07d}] {sent}\n".encode("utf-8"))
        line_no += 1
    return bytes(buf[:target])


def _generate_jsonl_bytes(target: int, seed: int = 1) -> bytes:
    rng = random.Random(seed)
    levels = ("INFO", "WARN", "DEBUG")
    ops = ("mount", "exec", "commit", "unmount", "stat", "read")
    buf = bytearray()
    i = 0
    while len(buf) < target:
        rec = {
            "ts": f"2026-12-02T10:{(i // 3600) % 60:02d}:{(i // 60) % 60:02d}.{i % 1000:03d}Z",
            "seq": i,
            "level": levels[i % 3],
            "op": ops[i % len(ops)],
            "dur_ms": round(rng.uniform(0.5, 45.0), 2),
            "path": f"d{i % 100:02d}/f{i % 1000:03d}.py",
        }
        buf.extend((json.dumps(rec) + "\n").encode("utf-8"))
        i += 1
    return bytes(buf[:target])


def _generate_sqlite_bytes(target: int) -> bytes:
    with tempfile.TemporaryDirectory(prefix="lfs-m10-sql-") as td:
        db = Path(td) / "sample.db"
        conn = sqlite3.connect(str(db))
        conn.execute("PRAGMA page_size = 4096")
        conn.execute("CREATE TABLE logs (id INTEGER PRIMARY KEY, tag TEXT, body TEXT)")
        rng = random.Random(1)
        alpha = "abcdefghijklmnopqrstuvwxyz0123456789"
        rows = [(i, f"tag_{i % 50}", "".join(rng.choices(alpha, k=280))) for i in range(1, 95_000)]
        conn.executemany("INSERT INTO logs VALUES (?, ?, ?)", rows)
        conn.commit()
        conn.close()
        return db.read_bytes()


def _generate_zip_bytes(target: int, src_bytes: bytes) -> bytes:
    # Pack incompressible-after-deflate zip archive (~target bytes)
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        chunk_sz = 1024 * 1024
        idx = 0
        while out.tell() < target:
            # Mix random-like slice from openssl via deterministic PRNG bytes so deflated output reaches ~target
            rng = random.Random(1000 + idx)
            zf.writestr(f"part_{idx:03d}.bin", rng.randbytes(chunk_sz))
            idx += 1
    return out.getvalue()


def _run_m01(cli: LayerFSCLI, cleanup: CampaignCleanup, backend: StoreBackend) -> StorageRowResult:
    """M01: one `apply` writing 10,000 files of 0-4,096 B in 100 directories."""
    store, project, _ = make_row_names("compression", "M01")
    tracker = ResourceTracker(backend=backend)
    wfu = WholeFileUniqueTracker()
    try:
        with tempfile.TemporaryDirectory(prefix="lfs-m01-") as td:
            td_p = Path(td)
            empty_dir = td_p / "empty"
            empty_dir.mkdir()
            c_res = backend.create(cli, tracker, store, timeout_s=60.0)
            if not c_res.ok:
                return StorageRowResult("M01", "file", 1, False, outcome="failed", reason=f"store create: {c_res.error}")
            ok, empty_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult("M01", "file", 1, False, outcome="failed", reason=err)
            empty_size = int(empty_st.get("size", 0))

            res = cli.call(["project", "init", f"{store}/{project}", str(empty_dir)], timeout_s=60.0)
            if not res.ok:
                return StorageRowResult("M01", "file", 1, False, outcome="failed", reason=f"init: {res.error}")
            res = cli.call(["branch", "fork", f"{store}/{project}", "lane", "main"], timeout_s=60.0)
            if not res.ok:
                return StorageRowResult("M01", "file", 1, False, outcome="failed", reason=f"fork: {res.error}")

            rng = random.Random(1)
            alpha = "abcdefghijklmnopqrstuvwxyz0123456789 \n"
            tpl = "".join(rng.choices(alpha, k=4096)) * 2
            changes = [{"op": "mkdir", "path": f"/d{d}"} for d in range(100)]
            for i in range(10_000):
                sz = (i * 37) % 4097
                off = (i * 13) % 4096
                body = tpl[off : off + sz] if sz else ""
                wfu.add_text(body)
                changes.append({"op": "write", "path": f"/d{i // 100}/f{i % 100}", "content": body})
            cf = td_p / "changes.json"
            cf.write_text(json.dumps(changes), encoding="utf-8")
            res = cli.call(["file", "apply", f"{store}/{project}", "lane", "--from", str(cf)], timeout_s=180.0)
            if not res.ok:
                return StorageRowResult("M01", "file", 1, False, outcome="failed", reason=f"apply: {res.error}")
            ok, final_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult("M01", "file", 1, False, outcome="failed", reason=err)
            final_size = int(final_st.get("size", 0))
            ok, commits, err = probe_commits_detail(cli, store, project, "lane")
            if not ok:
                return StorageRowResult("M01", "file", 1, False, outcome="failed", reason=err)
            # Exclude empty initial commit if present, keep only the apply commit
            non_empty = [c for c in commits if int(c.get("size", 0)) > 0] or commits[-1:]
            per_commit = [
                StorageCommitEntry(
                    index=idx + 1,
                    via=str(cm.get("via") or "file"),
                    size_b=int(cm.get("size") or 0),
                    new_canonical_b=int(cm.get("new_canonical_bytes") or 0),
                    new_stored_b=int(cm.get("new_stored_bytes") or 0),
                    new_metadata_b=int(cm.get("new_metadata_bytes") or 0),
                    store_size_after_b=final_size,
                )
                for idx, cm in enumerate(non_empty)
            ]
            raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
                empty_store_size_b=empty_size,
                final_store_size_b=final_size,
                per_commit=per_commit,
            )
            return StorageRowResult(
                case="M01",
                route="file",
                commits=len(per_commit),
                ok=True,
                raw_mb=raw_mb,
                stored_mb=stored_mb,
                raw_over_stored=r_over_s,
                dedup_x=dedup_x,
                compression_x=comp_x,
                whole_file_unique_b=wfu.total_bytes,
                per_commit=per_commit,
            )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker("M01", tracker, recs)


def _run_file_write_series(
    cli: LayerFSCLI,
    cleanup: CampaignCleanup,
    case_id: str,
    payloads: list[tuple[str, bytes]],
    backend: StoreBackend,
) -> StorageRowResult:
    """Write a sequence of `(path, bytes)` via `file write --from` (1 Commit each)."""
    store, project, _ = make_row_names("compression", case_id)
    tracker = ResourceTracker(backend=backend)
    wfu = WholeFileUniqueTracker()
    try:
        with tempfile.TemporaryDirectory(prefix=f"lfs-{case_id}-") as td:
            td_p = Path(td)
            empty_dir = td_p / "empty"
            empty_dir.mkdir()
            c_res = backend.create(cli, tracker, store, timeout_s=60.0)
            if not c_res.ok:
                return StorageRowResult(case_id, "file", len(payloads), False, outcome="failed", reason=f"store create: {c_res.error}")
            ok, empty_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case_id, "file", len(payloads), False, outcome="failed", reason=err)
            empty_size = int(empty_st.get("size", 0))

            if not cli.call(["project", "init", f"{store}/{project}", str(empty_dir)], timeout_s=60.0).ok:
                return StorageRowResult(case_id, "file", len(payloads), False, outcome="failed", reason="init failed")
            if not cli.call(["branch", "fork", f"{store}/{project}", "lane", "main"], timeout_s=60.0).ok:
                return StorageRowResult(case_id, "file", len(payloads), False, outcome="failed", reason="fork failed")

            sizes_after: list[int] = []
            for idx, (rel_path, blob) in enumerate(payloads, 1):
                wfu.add_bytes(blob)
                fp = td_p / f"blob_{idx}.bin"
                fp.write_bytes(blob)
                res = cli.call(
                    ["file", "write", f"{store}/{project}", "lane", "/" + rel_path.lstrip("/"), "--from", str(fp)],
                    timeout_s=180.0,
                )
                if not res.ok:
                    return StorageRowResult(case_id, "file", len(payloads), False, outcome="failed", reason=f"file write {rel_path}: {res.error}")
                ok, st, err = probe_store_stats(cli, store, backend=backend)
                if not ok:
                    return StorageRowResult(case_id, "file", len(payloads), False, outcome="failed", reason=err)
                sizes_after.append(int(st.get("size", 0)))

            final_size = sizes_after[-1] if sizes_after else empty_size
            ok, commits, err = probe_commits_detail(cli, store, project, "lane")
            if not ok:
                return StorageRowResult(case_id, "file", len(payloads), False, outcome="failed", reason=err)
            # Drop the initial empty commit so per_commit matches the N file-write commits
            non_empty = [c for c in commits if int(c.get("size", 0)) > 0]
            if len(non_empty) > len(payloads):
                non_empty = non_empty[-len(payloads):]
            per_commit = [
                StorageCommitEntry(
                    index=idx + 1,
                    via=str(cm.get("via") or "file"),
                    size_b=int(cm.get("size") or 0),
                    new_canonical_b=int(cm.get("new_canonical_bytes") or 0),
                    new_stored_b=int(cm.get("new_stored_bytes") or 0),
                    new_metadata_b=int(cm.get("new_metadata_bytes") or 0),
                    store_size_after_b=sizes_after[idx] if idx < len(sizes_after) else final_size,
                )
                for idx, cm in enumerate(non_empty)
            ]
            raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
                empty_store_size_b=empty_size,
                final_store_size_b=final_size,
                per_commit=per_commit,
            )
            return StorageRowResult(
                case=case_id,
                route="file",
                commits=len(per_commit),
                ok=True,
                raw_mb=raw_mb,
                stored_mb=stored_mb,
                raw_over_stored=r_over_s,
                dedup_x=dedup_x,
                compression_x=comp_x,
                whole_file_unique_b=wfu.total_bytes,
                per_commit=per_commit,
            )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker(case_id, tracker, recs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-storage/compression")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    env_raw = json.loads(Path(args.env).read_text(encoding="utf-8"))
    bench_data = Path(env_raw["bench_data_dir"])
    click_dir = bench_data / "click"
    s1_dir = bench_data / "s1"

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()

    rows: list[StorageRowResult] = []
    print("[compression] running M01...", flush=True)
    rows.append(_run_m01(cli, cleanup, backend))
    print(f"[compression] M01: ok={rows[-1].ok} stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    # M07: 64 MiB random, 64 MiB zeros, 64 MiB text
    print("[compression] running M07...", flush=True)
    rand64 = cache_root / "m07-rand64.bin"
    if not (rand64.is_file() and rand64.stat().st_size == 64 * 1024 * 1024):
        generate_openssl_random_file(rand64, 64 * 1024 * 1024, key_hex=BIG_KEY_HEX, iv_hex=BIG_IV_HEX)
    m07_payloads = [
        ("rand64.bin", rand64.read_bytes()),
        ("zeros64.bin", b"\x00" * (64 * 1024 * 1024)),
        ("text64.txt", _generate_text_bytes(64 * 1024 * 1024, seed=1)),
    ]
    rows.append(_run_file_write_series(cli, cleanup, "M07", m07_payloads, backend))
    print(f"[compression] M07: ok={rows[-1].ok} stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    # M10: 7 data types, ~32 MiB each
    print("[compression] running M10...", flush=True)
    sz32 = 32 * 1024 * 1024
    rand32 = cache_root / "m10-rand32.bin"
    if not (rand32.is_file() and rand32.stat().st_size == sz32):
        generate_openssl_random_file(rand32, sz32, key_hex=ALT_KEY_HEX, iv_hex=ALT_IV_HEX)
    click_py = _repeat_to_size(_collect_ext_bytes(click_dir, (".py",)), sz32)
    min_js = _repeat_to_size(_collect_ext_bytes(s1_dir, (".min.js", ".js")), sz32)
    s1_json = _repeat_to_size(_collect_ext_bytes(s1_dir, (".json",)), sz32)
    jsonl_b = _generate_jsonl_bytes(sz32, seed=1)
    sqlite_b = _generate_sqlite_bytes(sz32)
    zip_b = _generate_zip_bytes(sz32, click_py)
    m10_payloads = [
        ("01_source_click.py", click_py),
        ("02_minified_s1.js", min_js),
        ("03_s1_data.json", s1_json),
        ("04_logs.jsonl", jsonl_b),
        ("05_app.sqlite", sqlite_b),
        ("06_archive.zip", zip_b),
        ("07_random.bin", rand32.read_bytes()),
    ]
    rows.append(_run_file_write_series(cli, cleanup, "M10", m10_payloads, backend))
    print(f"[compression] M10: ok={rows[-1].ok} stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    host_end = capture_host_metrics()
    by_case = {r.case: r for r in rows if r.ok}
    obs: list[str] = []
    if "M01" in by_case:
        r = by_case["M01"]
        net_b = int((r.stored_mb or 0.0) * 1_000_000)
        obs.append(f"M01 (10,000 tiny files): Raw {fmt_mb(r.raw_mb)} MB, Stored {fmt_mb(r.stored_mb)} MB (~{net_b / 10_000:.0f} B/file net stored).")
    if "M07" in by_case and len(by_case["M07"].per_commit) >= 3:
        c = by_case["M07"].per_commit
        obs.append(
            f"M07 (64 MiB each): random new_stored={c[0].new_stored_b / 1e6:.2f} MB, "
            f"zeros={c[1].new_stored_b / 1e6:.2f} MB, text={c[2].new_stored_b / 1e6:.2f} MB."
        )
    if "M10" in by_case and len(by_case["M10"].per_commit) >= 7:
        labels = ("click.py", "min.js", "json", "jsonl", "sqlite", "zip", "random")
        parts = []
        for lbl, cm in zip(labels, by_case["M10"].per_commit):
            ratio = (cm.new_canonical_b / cm.new_stored_b) if cm.new_stored_b > 0 else 0.0
            parts.append(f"{lbl} {ratio:.2f}×")
        obs.append("M10 per-type compression ratios (canonical ÷ stored): " + ", ".join(parts) + ".")

    limitations = [
        f"Machine: {identity.machine_spec}; nothing timed; `file` route ({identity.store_spec}); Store `dedupe` field unused.",
        "M10 source code and JS/JSON inputs drawn from `layerfs-bench:v2` `/opt/layerfs-bench/data/{click,s1}`.",
    ]
    md = render_storage_report(
        batch="fs-storage",
        suite="compression",
        issue=221,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-storage/compression/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "compression", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "compression", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[compression] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
