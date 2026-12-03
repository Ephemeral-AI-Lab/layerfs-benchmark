#!/usr/bin/env python3
"""Runner entry point for `fs-workspace-one-shot/git-status` (#219)."""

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


def _ensure_git_tree(cache_root: Path, file_count: int) -> Path:
    dest = cache_root / f"tiny-git-{file_count}"
    marker = cache_root / f".tiny-git-{file_count}.ready"
    if not (marker.is_file() and (dest / ".git").is_dir()):
        generate_tiny_files_tree(dest, file_count, git_init=True)
        marker.write_text(f"{file_count}\n", encoding="utf-8")
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-workspace-one-shot/git-status")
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
        input_dir = _ensure_git_tree(cache_root, c.file_count)
        print(f"[git-status] running {c.case} ({c.size_label})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="git-status",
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
            f"[git-status] {c.case} ({c.size_label}): ok={row.ok} "
            f"M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)}",
            flush=True,
        )

    host_end = capture_host_metrics()
    mounts = [r.mount_ms if r.ok else None for r in rows]
    execs = [r.exec_ms if r.ok else None for r in rows]
    obs = [
        f"T7 Mount across 1k/10k/100k: {' / '.join(fmt_ms(v) for v in mounts)} ms (grows with size: {'yes' if grows_with_size(mounts) else 'no'}).",
        f"T7 `git status --porcelain` Exec across 1k/10k/100k: {' / '.join(fmt_ms(v) for v in execs)} ms (grows with size: {'yes' if grows_with_size(execs) else 'no'}).",
    ]
    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "100k row declares up to 300 s Store preparation budget and 25 s execution budget.",
    ]
    md = render_workspace_speed_report(
        batch="fs-workspace-one-shot",
        suite="git-status",
        issue=219,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-workspace-one-shot/git-status/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        size_axis_labels=["1k", "10k", "100k"],
    )
    report_path = write_report(REPO_ROOT, args.date, "git-status", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "git-status", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[git-status] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
