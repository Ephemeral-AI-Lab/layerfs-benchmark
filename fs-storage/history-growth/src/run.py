#!/usr/bin/env python3
"""Runner entry point for `fs-storage/history-growth` (#221)."""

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

from cases import HistoryGrowthCase, build_cases
from shared.src.cli import LayerFSCLI, capture_host_metrics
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
    StorageRowResult,
    compute_storage_headline,
    probe_commits_detail,
    probe_store_stats,
)
from shared.src.store import StoreBackend, add_store_arg, format_run_command, resolve_store_context


def _run_case(
    cli: LayerFSCLI,
    cleanup: CampaignCleanup,
    case: HistoryGrowthCase,
    base_dir: Path,
    base_state: PseudoTreeState,
    base_wfu_bytes: int,
    backend: StoreBackend,
) -> StorageRowResult:
    store, project, _ = make_row_names("historygrowth", case.case)
    tracker = ResourceTracker(backend=backend)
    try:
        with tempfile.TemporaryDirectory(prefix=f"lfs-{case.case}-") as td:
            td_p = Path(td)
            c_res = backend.create(cli, tracker, store, timeout_s=60.0)
            if not c_res.ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=f"store create: {c_res.error}")
            ok, empty_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=err)
            empty_size = int(empty_st.get("size", 0))

            res = cli.call(["project", "init", f"{store}/{project}", str(base_dir)], timeout_s=180.0)
            if not res.ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=f"init: {res.error}")
            ok, init_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case.case, "file", 0, False, outcome="failed", reason=err)
            init_store_size = int(init_st.get("size", 0))

            # Collect base commit entry from main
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

            shared_single_changes = (
                SeededEditGenerator(base_state.clone(), seed=1).next_commit_changes(5) if case.same_commit else None
            )

            branch_names = ["lane"] if case.branches == 1 else [f"b{i}" for i in range(1, case.branches + 1)]
            commit_seq = 1
            for b_idx, b_name in enumerate(branch_names, 1):
                res = cli.call(["branch", "fork", f"{store}/{project}", b_name, "main"], timeout_s=60.0)
                if not res.ok:
                    return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=f"fork {b_name}: {res.error}")
                gen = SeededEditGenerator(base_state.clone(), seed=b_idx)
                sizes_after_branch: list[int] = []
                for c_idx in range(case.commits_per_branch):
                    changes = shared_single_changes if shared_single_changes is not None else gen.next_commit_changes(5)
                    cf = td_p / f"{b_name}_{c_idx}.json"
                    cf.write_text(json.dumps(changes), encoding="utf-8")
                    res = cli.call(["file", "apply", f"{store}/{project}", b_name, "--from", str(cf)], timeout_s=60.0)
                    if not res.ok:
                        return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=f"apply {b_name}#{c_idx+1}: {res.error}")
                    ok, st, err = probe_store_stats(cli, store, backend=backend)
                    if not ok:
                        return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=err)
                    sizes_after_branch.append(int(st.get("size", 0)))

                ok, b_cms, err = probe_commits_detail(cli, store, project, b_name)
                if not ok:
                    return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=err)
                # New commits on this branch are the tail `commits_per_branch` entries
                branch_new = b_cms[-case.commits_per_branch :]
                for idx, cm in enumerate(branch_new):
                    commit_seq += 1
                    per_commit.append(
                        StorageCommitEntry(
                            index=commit_seq,
                            via=str(cm.get("via") or "file"),
                            size_b=int(cm.get("size") or 0),
                            new_canonical_b=int(cm.get("new_canonical_bytes") or 0),
                            new_stored_b=int(cm.get("new_stored_bytes") or 0),
                            new_metadata_b=int(cm.get("new_metadata_bytes") or 0),
                            store_size_after_b=sizes_after_branch[idx] if idx < len(sizes_after_branch) else sizes_after_branch[-1],
                        )
                    )

            ok, final_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case.case, "file", len(per_commit), False, outcome="failed", reason=err)
            final_size = int(final_st.get("size", 0))

            raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
                empty_store_size_b=empty_size,
                final_store_size_b=final_size,
                per_commit=per_commit,
            )
            # Whole-file copy-up reference: base + ~5 edited files (~6KB avg) per Commit (or full copy per branch for H02/H03)
            wfu_b = base_wfu_bytes + (len(per_commit) - 1) * 5 * 6_500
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
                per_commit=per_commit,
            )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker(case.case, tracker, recs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-storage/history-growth")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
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
        print(f"[history-growth] running {c.case}...", flush=True)
        r = _run_case(cli, cleanup, c, base_dir, base_state, wfu.total_bytes, backend)
        rows.append(r)
        print(f"[history-growth] {c.case}: ok={r.ok} raw={fmt_mb(r.raw_mb)}MB stored={fmt_mb(r.stored_mb)}MB", flush=True)

    host_end = capture_host_metrics()
    by_case = {r.case: r for r in rows if r.ok}
    obs: list[str] = []
    for cid in ("H01", "H02", "H03"):
        if cid in by_case:
            r = by_case[cid]
            base_s = r.per_commit[0].store_size_after_b if r.per_commit else 0
            final_s = r.per_commit[-1].store_size_after_b if r.per_commit else 0
            delta_mb = max(0, final_s - base_s) / 1e6
            obs.append(
                f"{cid}: {r.commits} Commits, Raw {fmt_mb(r.raw_mb)} MB → Stored {fmt_mb(r.stored_mb)} MB "
                f"({fmt_ratio(r.raw_over_stored)}); net growth after base = {delta_mb:.2f} MB."
            )

    limitations = [
        f"Machine: {identity.machine_spec}; nothing timed; `file` route; Store `dedupe` field unused.",
        "H01–H03 share the `#221` 10,000-file generated pseudo-source tree (~60 MB) with seeded 5-op Commits.",
    ]
    md = render_storage_report(
        batch="fs-storage",
        suite="history-growth",
        issue=221,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-storage/history-growth/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "history-growth", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "history-growth", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[history-growth] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
