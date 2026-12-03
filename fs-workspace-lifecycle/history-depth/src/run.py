#!/usr/bin/env python3
"""Runner entry point for `fs-workspace-lifecycle/history-depth` (#220)."""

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
from shared.src.generators import (
    PseudoTreeState,
    SeededEditGenerator,
    generate_pseudo_code_tree,
    make_workspace_edit_command,
    prepare_store_on_host,
)
from shared.src.report import (
    fmt_ms,
    grows_with_size,
    render_workspace_speed_report,
    save_local_evidence,
    write_report,
)
from shared.src.resources import CampaignCleanup
from shared.src.runner import WorkspaceRowResult, run_workspace_one_shot


def _ensure_pseudo_tree(cache_root: Path) -> tuple[Path, PseudoTreeState]:
    dest = cache_root / "pseudo-tree-10k"
    state = generate_pseudo_code_tree(dest, file_count=10_000, seed=1)
    return dest, state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-workspace-lifecycle/history-depth")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    base_dir, base_state = _ensure_pseudo_tree(cache_root)
    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()

    rows: list[WorkspaceRowResult] = []
    prep_times: list[str] = []
    for c in build_cases():
        gen = SeededEditGenerator(base_state.clone(), seed=1)
        prep_commits = [gen.next_commit_changes(5) for _ in range(c.depth)]
        next_cmd = make_workspace_edit_command(gen.next_commit_changes(5)) if c.run_exec_commit else None
        print(f"[history-depth] running {c.case} ({c.size_label})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="history-depth",
            case=c.case,
            size=c.size_label,
            branch="lane",
            command=next_cmd,
            run_commit=c.run_exec_commit,
            prepare_fn=lambda _cli, _tr, _s, _p, _commits=prep_commits, _pb=c.prep_budget_s: prepare_store_on_host(
                _cli,
                _tr,
                _s,
                _p,
                base_dir,
                branch="lane",
                commits_apply=_commits,
                move_to_machine=identity.machine,
                prep_budget_s=_pb,
            ),
            budget_s=c.budget_s,
            backend=backend,
        )
        rows.append(row)
        prep_times.append(f"{c.case} {c.size_label}: {row.prep_ms / 1000.0:.1f}s")
        print(
            f"[history-depth] {c.case} ({c.size_label}): ok={row.ok} prep={row.prep_ms/1000:.1f}s "
            f"M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)}",
            flush=True,
        )

    host_end = capture_host_metrics()
    by_case: dict[str, dict[str, WorkspaceRowResult]] = {}
    for r in rows:
        if r.ok:
            by_case.setdefault(r.case, {})[r.size] = r
    obs: list[str] = []
    for cid in ("H1", "H2"):
        smap = by_case.get(cid, {})
        mounts = [smap[s].mount_ms if s in smap else None for s in ("D=10", "D=100", "D=1000")]
        commits = [smap[s].commit_ms if s in smap else None for s in ("D=10", "D=100", "D=1000")]
        msg = f"{cid} Mount across D=10/100/1000: {' / '.join(fmt_ms(v) for v in mounts)} ms (grows: {'yes' if grows_with_size(mounts) else 'no'})"
        if any(v is not None for v in commits):
            msg += f"; Commit: {' / '.join(fmt_ms(v) for v in commits)} ms (grows: {'yes' if grows_with_size(commits) else 'no'})"
        obs.append(msg + ".")
    obs.append("Preparation times (outside timers): " + ", ".join(prep_times) + ".")

    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "D=1000 rows declare up to 300 s Store preparation budget.",
    ]
    md = render_workspace_speed_report(
        batch="fs-workspace-lifecycle",
        suite="history-depth",
        issue=220,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-workspace-lifecycle/history-depth/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        size_axis_labels=["D=10", "D=100", "D=1000"],
    )
    report_path = write_report(REPO_ROOT, args.date, "history-depth", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "history-depth", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[history-depth] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
