#!/usr/bin/env python3
"""Runner entry point for `fs-storage/compact` (#221)."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import CompactCase, build_cases
from shared.src.cli import LayerFSCLI, capture_host_metrics, load_env_metadata
from shared.src.generators import (
    PseudoTreeState,
    SeededEditGenerator,
    WholeFileUniqueTracker,
    generate_pseudo_code_tree,
)
from shared.src.report import fmt_mb, fmt_ratio, render_storage_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup, ResourceTracker, make_row_names
from shared.src.runner import (
    StorageCommitEntry,
    StorageCompactInfo,
    StorageRowResult,
    compute_storage_headline,
    probe_commits_detail,
    probe_store_stats,
)


def _run_case(
    cli: LayerFSCLI,
    cleanup: CampaignCleanup,
    case: CompactCase,
    base_dir: Path,
    base_state: PseudoTreeState,
    base_wfu_bytes: int,
) -> StorageRowResult:
    store, project, _ = make_row_names("compact", case.case)
    tracker = ResourceTracker()
    try:
        with tempfile.TemporaryDirectory(prefix=f"lfs-{case.case}-") as td:
            td_p = Path(td)
            if not cli.call(["store", "create", store], timeout_s=60.0).ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason="store create failed")
            tracker.add_store(store)
            ok, empty_st, err = probe_store_stats(cli, store)
            if not ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=err)
            empty_size = int(empty_st.get("size", 0))

            res = cli.call(["project", "init", f"{store}/{project}", str(base_dir)], timeout_s=180.0)
            if not res.ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=f"init: {res.error}")
            ok, init_st, err = probe_store_stats(cli, store)
            if not ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=err)
            init_store_size = int(init_st.get("size", 0))

            ok, main_cms, err = probe_commits_detail(cli, store, project, "main")
            if not ok or not main_cms:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=err or "no main commit")
            base_cm = main_cms[-1]
            per_commit: list[StorageCommitEntry] = [
                StorageCommitEntry(
                    index=1,
                    via=str(base_cm.get("via") or "init"),
                    size_b=int(base_cm.get("size") or 0),
                    new_canonical_b=int(base_cm["new_canonical_bytes"]) if base_cm.get("new_canonical_bytes") is not None else int(init_st.get("canonical_bytes") or 0),
                    new_stored_b=int(base_cm["new_stored_bytes"]) if base_cm.get("new_stored_bytes") is not None else int(init_st.get("stored_bytes") or 0),
                    new_metadata_b=int(base_cm["new_metadata_bytes"]) if base_cm.get("new_metadata_bytes") is not None else int(init_st.get("metadata_bytes") or 0),
                    store_size_after_b=init_store_size,
                )
            ]

            branch_names = [f"b{i}" for i in range(1, case.total_branches + 1)]
            commit_seq = 1
            for b_idx, b_name in enumerate(branch_names, 1):
                res = cli.call(["branch", "fork", f"{store}/{project}", b_name, "main"], timeout_s=60.0)
                if not res.ok:
                    return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=f"fork {b_name}: {res.error}")
                gen = SeededEditGenerator(base_state.clone(), seed=b_idx)
                for c_idx in range(case.commits_per_branch):
                    changes = gen.next_commit_changes(5)
                    cf = td_p / f"{b_name}_{c_idx}.json"
                    cf.write_text(json.dumps(changes), encoding="utf-8")
                    res = cli.call(["file", "apply", f"{store}/{project}", b_name, "--from", str(cf)], timeout_s=60.0)
                    if not res.ok:
                        return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=f"apply {b_name}#{c_idx+1}: {res.error}")
                # Probe Store size once per branch (and collect detail commits for surviving branches)
                ok, st_b, err = probe_store_stats(cli, store)
                if not ok:
                    return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=err)
                sz_b = int(st_b.get("size", 0))
                ok, b_cms, err = probe_commits_detail(cli, store, project, b_name)
                if not ok:
                    return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=err)
                for cm in b_cms[-case.commits_per_branch :]:
                    commit_seq += 1
                    per_commit.append(
                        StorageCommitEntry(
                            index=commit_seq,
                            via=str(cm.get("via") or "file"),
                            size_b=int(cm.get("size") or 0),
                            new_canonical_b=int(cm.get("new_canonical_bytes") or 0),
                            new_stored_b=int(cm.get("new_stored_bytes") or 0),
                            new_metadata_b=int(cm.get("new_metadata_bytes") or 0),
                            store_size_after_b=sz_b,
                        )
                    )

            ok, before_st, err = probe_store_stats(cli, store)
            if not ok:
                return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=err)
            before_size = int(before_st.get("size", 0))
            before_stored = int(before_st.get("stored_bytes", 0))

            # Remove first `remove_branches` branches
            for b_name in branch_names[: case.remove_branches]:
                res = cli.call(["branch", "remove", f"{store}/{project}", b_name], timeout_s=60.0)
                if not res.ok:
                    return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=f"branch remove {b_name}: {res.error}")

            # Run `store compact s --detail`
            cp_res = cli.call(["store", "compact", store, "--detail"], timeout_s=300.0)
            if not cp_res.ok or not isinstance(cp_res.data, dict):
                return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=f"store compact: {cp_res.error}")

            ok, after_st, err = probe_store_stats(cli, store)
            if not ok:
                return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=err)
            after_size = int(after_st.get("size", 0))
            after_stored = int(after_st.get("stored_bytes", 0))

            compact_info = StorageCompactInfo(
                before_store_size_b=before_size,
                after_store_size_b=after_size,
                before_stored_b=before_stored,
                after_stored_b=after_stored,
                before_branches=case.total_branches + 1,  # including main
                after_branches=(case.total_branches - case.remove_branches) + 1,
                freed_bytes=int(cp_res.data.get("freed_bytes", 0)),
                dead_bytes=int(cp_res.data.get("dead_bytes", 0)),
                reusable_bytes=int(cp_res.data.get("reusable_bytes", 0)),
                peak_temp_bytes=int(cp_res.data.get("peak_temp_bytes", 0)),
                residue_bytes=int(cp_res.data.get("residue_bytes", 0)),
                zero_reasons=cp_res.data.get("zero_reasons", []),
            )

            # Keep per_commit concise for R2 (501 commits -> keep headline accurate on full per_commit)
            raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
                empty_store_size_b=empty_size,
                final_store_size_b=after_size,
                per_commit=per_commit,
            )
            surviving = case.total_branches - case.remove_branches
            wfu_b = base_wfu_bytes + surviving * case.commits_per_branch * 5 * 6_500
            # Keep representative summary commits in table (base + first 5 + last 5) if huge
            display_commits = per_commit if len(per_commit) <= 30 else [*per_commit[:6], *per_commit[-5:]]
            return StorageRowResult(
                case=case.case,
                route="file",
                commits=len(per_commit),
                ok=True,
                raw_mb=raw_mb,
                stored_mb=stored_mb,
                raw_over_stored=r_over_s,
                dedup_x=dedup_x,
                compression_x=comp_x,
                whole_file_unique_b=wfu_b,
                per_commit=display_commits,
                compact=compact_info,
            )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker(case.case, tracker, recs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-storage/compact")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    args = parser.parse_args(argv)

    cli_path, layerfs_root, bundle_dir, identity = load_env_metadata(args.env)
    cli = LayerFSCLI(cli_path, layerfs_root, bundle_dir=bundle_dir)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    base_dir = cache_root / "pseudo-tree-10k"
    base_state = generate_pseudo_code_tree(base_dir, file_count=10_000, seed=1)
    wfu = WholeFileUniqueTracker()
    wfu.add_directory(base_dir)

    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()

    rows: list[StorageRowResult] = []
    for c in build_cases():
        print(f"[compact] running {c.case} ({c.total_branches} branches, remove {c.remove_branches})...", flush=True)
        r = _run_case(cli, cleanup, c, base_dir, base_state, wfu.total_bytes)
        rows.append(r)
        if r.ok and r.compact:
            print(
                f"[compact] {c.case}: freed={r.compact.freed_bytes:,} B "
                f"size {r.compact.before_store_size_b:,} -> {r.compact.after_store_size_b:,} B",
                flush=True,
            )
        else:
            print(f"[compact] {c.case}: ok={r.ok} reason={r.reason}", flush=True)

    host_end = capture_host_metrics()
    obs: list[str] = []
    for r in rows:
        if r.ok and r.compact:
            cp = r.compact
            obs.append(
                f"{r.case}: `freed_bytes` = {cp.freed_bytes:,} B (`dead_bytes` = {cp.dead_bytes:,} B, "
                f"`reusable_bytes` = {cp.reusable_bytes:,} B); Store `size` {cp.before_store_size_b / 1e6:.2f} MB → "
                f"{cp.after_store_size_b / 1e6:.2f} MB; `stored_bytes` {cp.before_stored_b / 1e6:.2f} MB → {cp.after_stored_b / 1e6:.2f} MB."
            )
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")

    limitations = [
        f"Run on local {identity.host_arch} WSL2; nothing timed; host `file` route; 2.0 `store compact --detail` used unmodified.",
        "For readability, Per Commit tables on >30-commit rows display base + first 5 + last 5 Commits; Headline aggregates all Commits.",
    ]
    md = render_storage_report(
        batch="fs-storage",
        suite="compact",
        issue=221,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=f"python3 fs-storage/compact/src/run.py --env {args.env}",
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "compact", identity.layerfs_commit, md)
    save_local_evidence(REPO_ROOT, args.date, "compact", identity.layerfs_commit, {"rows": rows})
    print(f"[compact] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
