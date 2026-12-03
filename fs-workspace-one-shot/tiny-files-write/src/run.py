#!/usr/bin/env python3
"""Runner entry point for `fs-workspace-one-shot/tiny-files-write` (#219)."""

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
from shared.src.report import (
    fmt_ms,
    grows_with_size,
    render_workspace_speed_report,
    save_local_evidence,
    write_report,
)
from shared.src.resources import CampaignCleanup
from shared.src.runner import WorkspaceRowResult, run_workspace_one_shot


def _ensure_input_dir(cache_root: Path, file_count: int, starts_empty: bool) -> Path:
    if starts_empty:
        dest = cache_root / "empty-dir"
        dest.mkdir(parents=True, exist_ok=True)
        return dest
    dest = cache_root / f"tiny-tree-{file_count}"
    marker = cache_root / f".tiny-tree-{file_count}.ready"
    if not (marker.is_file() and dest.is_dir()):
        generate_tiny_files_tree(dest, file_count)
        marker.write_text(f"{file_count}\n", encoding="utf-8")
    return dest


def _summarize_observations(rows: list[WorkspaceRowResult]) -> list[str]:
    by_case: dict[str, dict[str, WorkspaceRowResult]] = {}
    for r in rows:
        if r.ok:
            by_case.setdefault(r.case, {})[r.size] = r
    obs: list[str] = []
    if "T4" in by_case:
        commits = [by_case["T4"][s].commit_ms if s in by_case["T4"] else None for s in ("1k", "10k", "100k")]
        mounts = [by_case["T4"][s].mount_ms if s in by_case["T4"] else None for s in ("1k", "10k", "100k")]
        obs.append(
            f"T4 Commit across 1k/10k/100k: {' / '.join(fmt_ms(v) for v in commits)} ms "
            f"(grows with size: {'yes' if grows_with_size(commits) else 'no'}); "
            f"Mount: {' / '.join(fmt_ms(v) for v in mounts)} ms."
        )
    if "T5" in by_case:
        for s in ("1k", "10k"):
            if s in by_case["T5"]:
                r = by_case["T5"][s]
                obs.append(f"T5 ({s} created in empty Workspace): Exec {fmt_ms(r.exec_ms)} ms, Commit {fmt_ms(r.commit_ms)} ms, Unmount {fmt_ms(r.unmount_ms)} ms.")
    if "T6" in by_case:
        unmounts = [by_case["T6"][s].unmount_ms if s in by_case["T6"] else None for s in ("1k", "10k", "100k")]
        commits = [by_case["T6"][s].commit_ms if s in by_case["T6"] else None for s in ("1k", "10k", "100k")]
        obs.append(
            f"T6 (delete all files) Commit across 1k/10k/100k: {' / '.join(fmt_ms(v) for v in commits)} ms; "
            f"Unmount: {' / '.join(fmt_ms(v) for v in unmounts)} ms."
        )
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")
    return obs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-workspace-one-shot/tiny-files-write")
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
        input_dir = _ensure_input_dir(cache_root, c.file_count, c.starts_empty)
        print(f"[tiny-files-write] running {c.case} ({c.size_label})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="tiny-files-write",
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
            f"[tiny-files-write] {c.case} ({c.size_label}): ok={row.ok} "
            f"M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)}",
            flush=True,
        )

    host_end = capture_host_metrics()
    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "T5 10k and all 100k rows declare a 25 s row budget; 100k rows declare up to 300 s Store preparation budget.",
    ]
    md = render_workspace_speed_report(
        batch="fs-workspace-one-shot",
        suite="tiny-files-write",
        issue=219,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-workspace-one-shot/tiny-files-write/src/run.py", args.env, args.store),
        rows=rows,
        observations=_summarize_observations(rows),
        limitations=limitations,
        cleanup=cleanup,
        size_axis_labels=["1k", "10k", "100k"],
    )
    report_path = write_report(REPO_ROOT, args.date, "tiny-files-write", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "tiny-files-write", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[tiny-files-write] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
