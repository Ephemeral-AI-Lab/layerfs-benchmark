#!/usr/bin/env python3
"""Runner entry point for `fs-storage/dedupe` (#221)."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from shared.src.cli import LayerFSCLI, capture_host_metrics
from shared.src.generators import WholeFileUniqueTracker, generate_openssl_random_file
from shared.src.report import fmt_mb, fmt_ratio, render_storage_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup, ResourceTracker, make_row_names
from shared.src.runner import (
    StorageCommitEntry,
    StorageRowResult,
    compute_storage_headline,
    probe_commits_detail,
    probe_store_stats,
)
from shared.src.store import StoreBackend, add_store_arg, format_run_command, resolve_store_context


def _ensure_m02_tree(cache_root: Path) -> Path:
    dest = cache_root / "m02-50mb-tree"
    marker = cache_root / ".m02-50mb-tree.ready"
    if not (marker.is_file() and (dest / "base").is_dir()):
        base = dest / "base"
        base.mkdir(parents=True, exist_ok=True)
        # 50 deterministic files x 1,000,000 B = 50,000,000 B
        for i in range(50):
            key = f"{i + 1:032x}"
            iv = f"{(i + 1) * 7:032x}"
            generate_openssl_random_file(base / f"chunk_{i:02d}.bin", 1_000_000, key_hex=key, iv_hex=iv)
        marker.write_text("50000000\n", encoding="utf-8")
    return dest


def _run_m02(
    cli: LayerFSCLI,
    identity,
    cleanup: CampaignCleanup,
    cache_root: Path,
    backend: StoreBackend,
) -> StorageRowResult:
    store, project, sandbox = make_row_names("dedupe", "M02")
    tracker = ResourceTracker(backend=backend)
    try:
        src_dir = _ensure_m02_tree(cache_root)
        wfu = WholeFileUniqueTracker()
        wfu.add_directory(src_dir)

        c_create = backend.create(cli, tracker, store, timeout_s=60.0)
        if not c_create.ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"store create: {c_create.error}")
        ok, empty_stats, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=err)
        empty_size = int(empty_stats.get("size", 0))

        # Init with empty dir so both Commit 1 (base) and Commit 2 (10 copies) go through workspace/commit list
        res = cli.call(["project", "init", f"{store}/{project}", str(src_dir)], timeout_s=180.0)
        if not res.ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"project init: {res.error}")
        ok, s1_stats, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=err)
        size_after_1 = int(s1_stats.get("size", 0))

        res = cli.call(["branch", "fork", f"{store}/{project}", "lane", "main"], timeout_s=60.0)
        if not res.ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"branch fork: {res.error}")
        res = backend.place_on_machine(cli, store, identity.machine, timeout_s=180.0)
        if not res.ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"place store: {res.error}")
        res = cli.call(
            ["sandbox", "create", sandbox, "--machine", identity.machine, "--image", identity.image_tag],
            timeout_s=60.0,
        )
        if not res.ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"sandbox create: {res.error}")
        tracker.add_sandbox(sandbox)
        m_res = cli.call(["workspace", "mount", f"{store}/{project}", "lane", "--sandbox", sandbox], timeout_s=60.0)
        if not m_res.ok or not isinstance(m_res.data, dict) or not m_res.data.get("workspace"):
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"mount: {m_res.error}")
        ws = str(m_res.data["workspace"])
        tracker.add_workspace(ws)

        e_res = cli.exec_in_workspace(
            ws,
            "for i in 1 2 3 4 5 6 7 8 9 10; do cp -r base copy_$i; done",
            timeout_s=180.0,
        )
        if not e_res.ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"exec: {e_res.error}")
        c_res = cli.call(["workspace", "commit", ws], timeout_s=180.0)
        if not c_res.ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=f"commit: {c_res.error}")
        u_res = cli.call(["workspace", "unmount", ws], timeout_s=60.0)
        if u_res.ok:
            tracker.remove_workspace_record(ws)

        ok, final_stats, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=err)
        final_size = int(final_stats.get("size", 0))

        ok, main_commits, err = probe_commits_detail(cli, store, project, "main")
        if not ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=err)
        ok, lane_commits, err = probe_commits_detail(cli, store, project, "lane")
        if not ok:
            return StorageRowResult("M02", "workspace", 2, False, outcome="failed", reason=err)

        # Combine main's initial `project init` commit (Commit #1) + lane's copy commit (Commit #2)
        all_commits = [*(main_commits[-1:] if main_commits else []), *lane_commits]
        sizes_after = [size_after_1, final_size]
        per_commit: list[StorageCommitEntry] = []
        s1_can = int(s1_stats.get("canonical_bytes") or 0)
        s1_st = int(s1_stats.get("stored_bytes") or 0)
        s1_meta = int(s1_stats.get("metadata_bytes") or 0)
        for idx, cm in enumerate(all_commits):
            is_init = str(cm.get("via") or "") == "init"
            per_commit.append(
                StorageCommitEntry(
                    index=idx + 1,
                    via=str(cm.get("via") or "workspace"),
                    size_b=int(cm.get("size") or 0),
                    new_canonical_b=int(cm["new_canonical_bytes"]) if cm.get("new_canonical_bytes") is not None else (s1_can if is_init else 0),
                    new_stored_b=int(cm["new_stored_bytes"]) if cm.get("new_stored_bytes") is not None else (s1_st if is_init else 0),
                    new_metadata_b=int(cm["new_metadata_bytes"]) if cm.get("new_metadata_bytes") is not None else (s1_meta if is_init else 0),
                    store_size_after_b=sizes_after[idx] if idx < len(sizes_after) else final_size,
                )
            )
        raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
            empty_store_size_b=empty_size,
            final_store_size_b=final_size,
            per_commit=per_commit,
        )
        # Whole-file copy-up: 11 full trees if each copy is separate files on overlayfs
        wfu_total = wfu.total_bytes * 11
        return StorageRowResult(
            case="M02",
            route="workspace",
            commits=len(per_commit),
            ok=True,
            raw_mb=raw_mb,
            stored_mb=stored_mb,
            raw_over_stored=r_over_s,
            dedup_x=dedup_x,
            compression_x=comp_x,
            whole_file_unique_b=wfu_total,
            per_commit=per_commit,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker("M02", tracker, recs)


def _run_m09(
    cli: LayerFSCLI,
    cleanup: CampaignCleanup,
    case_id: str,
    project_count: int,
    s1_dir: Path,
    s1_wfu_bytes: int,
    backend: StoreBackend,
) -> StorageRowResult:
    store, _, _ = make_row_names("dedupe", case_id)
    tracker = ResourceTracker(backend=backend)
    try:
        res = backend.create(cli, tracker, store, timeout_s=60.0)
        if not res.ok:
            return StorageRowResult(case_id, "init", project_count, False, outcome="failed", reason=f"store create: {res.error}")
        ok, empty_stats, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult(case_id, "init", project_count, False, outcome="failed", reason=err)
        empty_size = int(empty_stats.get("size", 0))

        per_commit: list[StorageCommitEntry] = []
        prev_canonical = 0
        prev_stored = 0
        prev_meta = 0
        final_size = empty_size

        for idx in range(1, project_count + 1):
            pname = f"p{idx}"
            res = cli.call(["project", "init", f"{store}/{pname}", str(s1_dir)], timeout_s=300.0)
            if not res.ok:
                return StorageRowResult(case_id, "init", project_count, False, outcome="failed", reason=f"project init {pname}: {res.error}")
            ok, st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case_id, "init", project_count, False, outcome="failed", reason=err)
            final_size = int(st.get("size", 0))
            cur_canonical = int(st.get("canonical_bytes") or 0)
            cur_stored = int(st.get("stored_bytes") or 0)
            cur_meta = int(st.get("metadata_bytes") or 0)
            # Also read commit list --detail for exact Commit `size`
            ok_c, cms, _ = probe_commits_detail(cli, store, pname, "main")
            cm_last = cms[-1] if (ok_c and cms) else {}
            c_size = int(cm_last["size"]) if cm_last.get("size") is not None else max(0, cur_canonical - prev_canonical)
            new_can = int(cm_last["new_canonical_bytes"]) if cm_last.get("new_canonical_bytes") is not None else max(0, cur_canonical - prev_canonical)
            new_st = int(cm_last["new_stored_bytes"]) if cm_last.get("new_stored_bytes") is not None else max(0, cur_stored - prev_stored)
            new_me = int(cm_last["new_metadata_bytes"]) if cm_last.get("new_metadata_bytes") is not None else max(0, cur_meta - prev_meta)
            per_commit.append(
                StorageCommitEntry(
                    index=idx,
                    via="init",
                    size_b=c_size,
                    new_canonical_b=new_can,
                    new_stored_b=new_st,
                    new_metadata_b=new_me,
                    store_size_after_b=final_size,
                )
            )
            prev_canonical, prev_stored, prev_meta = cur_canonical, cur_stored, cur_meta

        raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
            empty_store_size_b=empty_size,
            final_store_size_b=final_size,
            per_commit=per_commit,
        )
        return StorageRowResult(
            case=case_id,
            route="init",
            commits=project_count,
            ok=True,
            raw_mb=raw_mb,
            stored_mb=stored_mb,
            raw_over_stored=r_over_s,
            dedup_x=dedup_x,
            compression_x=comp_x,
            whole_file_unique_b=s1_wfu_bytes * project_count,
            per_commit=per_commit,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker(case_id, tracker, recs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-storage/dedupe")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    env_raw = json.loads(Path(args.env).read_text(encoding="utf-8"))
    bench_data = Path(env_raw["bench_data_dir"])
    s1_dir = bench_data / "s1"

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()

    s1_wfu = WholeFileUniqueTracker()
    s1_wfu.add_directory(s1_dir)

    rows: list[StorageRowResult] = []
    print("[dedupe] running M02...", flush=True)
    rows.append(_run_m02(cli, identity, cleanup, cache_root, backend))
    print(f"[dedupe] M02: ok={rows[-1].ok} raw={fmt_mb(rows[-1].raw_mb)}MB stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    print("[dedupe] running M09-10p...", flush=True)
    rows.append(_run_m09(cli, cleanup, "M09-10p", 10, s1_dir, s1_wfu.total_bytes, backend))
    print(f"[dedupe] M09-10p: ok={rows[-1].ok} raw={fmt_mb(rows[-1].raw_mb)}MB stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    print("[dedupe] running M09-1p...", flush=True)
    rows.append(_run_m09(cli, cleanup, "M09-1p", 1, s1_dir, s1_wfu.total_bytes, backend))
    print(f"[dedupe] M09-1p: ok={rows[-1].ok} raw={fmt_mb(rows[-1].raw_mb)}MB stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    host_end = capture_host_metrics()
    by_case = {r.case: r for r in rows if r.ok}
    obs: list[str] = []
    if "M02" in by_case:
        r = by_case["M02"]
        c2 = r.per_commit[1] if len(r.per_commit) >= 2 else None
        obs.append(
            f"M02 (50 MB tree + 10× `cp -r`): Raw {fmt_mb(r.raw_mb)} MB vs Stored {fmt_mb(r.stored_mb)} MB "
            f"({fmt_ratio(r.raw_over_stored)}); 2nd Commit new stored bytes = {c2.new_stored_b if c2 else 'n/a'} B."
        )
    if "M09-10p" in by_case and "M09-1p" in by_case:
        r10, r1 = by_case["M09-10p"], by_case["M09-1p"]
        sep_10 = (r1.stored_mb or 0.0) * 10.0
        obs.append(
            f"M09 (S1 `node_modules`): 10 projects in 1 Store = {fmt_mb(r10.stored_mb)} MB "
            f"({fmt_ratio(r10.raw_over_stored)} vs {fmt_mb(r10.raw_mb)} MB raw) against 10 separate Stores ≈ {sep_10:.2f} MB "
            f"(1 project alone = {fmt_mb(r1.stored_mb)} MB)."
        )
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")

    limitations = [
        f"Machine: {identity.machine_spec}; nothing timed; bytes read from `store get --with stats` and `commit list --detail` (Store `dedupe` field unused).",
        "S1 `node_modules` exported once from `layerfs-bench:v2` `/opt/layerfs-bench/data/s1`.",
    ]
    md = render_storage_report(
        batch="fs-storage",
        suite="dedupe",
        issue=221,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-storage/dedupe/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "dedupe", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "dedupe", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[dedupe] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
