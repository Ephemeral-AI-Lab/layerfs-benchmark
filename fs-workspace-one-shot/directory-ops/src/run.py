#!/usr/bin/env python3
"""Runner entry point for `fs-workspace-one-shot/directory-ops` (#219)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import build_cases
from shared.src.cli import capture_host_metrics
from shared.src.store import add_store_arg, format_run_command, resolve_store_context
from shared.src.generators import generate_tiny_files_tree, prepare_store_on_host
from shared.src.report import fmt_ms, render_workspace_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import WorkspaceRowResult, run_workspace_one_shot


def _ensure_input_dir(cache_root: Path, starts_empty: bool) -> Path:
    if starts_empty:
        dest = cache_root / "empty-dir"
        dest.mkdir(parents=True, exist_ok=True)
        return dest
    dest = cache_root / "dir-ops-tree-10k"
    marker = cache_root / ".dir-ops-tree-10k.ready"
    if not (marker.is_file() and (dest / "tree").is_dir()):
        generate_tiny_files_tree(dest, 10_000, subdir="tree")
        marker.write_text("10000\n", encoding="utf-8")
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-workspace-one-shot/directory-ops")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()

    rows: list[WorkspaceRowResult] = []
    for c in build_cases():
        input_dir = _ensure_input_dir(cache_root, c.starts_empty)
        print(f"[directory-ops] running {c.case} ({c.size_label})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="directory-ops",
            case=c.case,
            size=c.size_label,
            branch="lane",
            command=c.command,
            prepare_fn=lambda _cli, _tr, _s, _p, _dir=input_dir, _pb=c.prep_budget_s: prepare_store_on_host(
                _cli, _tr, _s, _p, _dir, branch="lane", move_to_machine=identity.machine, prep_budget_s=_pb
            ),
            budget_s=c.budget_s,
            backend=backend,
        )
        rows.append(row)
        print(
            f"[directory-ops] {c.case}: ok={row.ok} "
            f"M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)}",
            flush=True,
        )

    host_end = capture_host_metrics()
    by_case = {r.case: r for r in rows if r.ok}
    obs: list[str] = []
    if "N1" in by_case:
        r = by_case["N1"]
        obs.append(f"N1 (`mv tree tree2`, 10k files): Exec {fmt_ms(r.exec_ms)} ms, Commit {fmt_ms(r.commit_ms)} ms, Unmount {fmt_ms(r.unmount_ms)} ms.")
    if "N2" in by_case:
        r = by_case["N2"]
        obs.append(f"N2 (`rm -rf tree`, 10k files): Exec {fmt_ms(r.exec_ms)} ms, Commit {fmt_ms(r.commit_ms)} ms, Unmount {fmt_ms(r.unmount_ms)} ms.")
    if "N3" in by_case:
        r = by_case["N3"]
        obs.append(f"N3 (50-level `mkdir -p` + 4 KiB leaf): Exec {fmt_ms(r.exec_ms)} ms, Commit {fmt_ms(r.commit_ms)} ms, Unmount {fmt_ms(r.unmount_ms)} ms.")
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")

    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "One sample per row on independent Stores; no plain-directory reference rows per #219.",
    ]
    md = render_workspace_speed_report(
        batch="fs-workspace-one-shot",
        suite="directory-ops",
        issue=219,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-workspace-one-shot/directory-ops/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "directory-ops", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "directory-ops", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[directory-ops] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
