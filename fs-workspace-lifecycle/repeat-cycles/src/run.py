#!/usr/bin/env python3
"""Runner entry point for `fs-workspace-lifecycle/repeat-cycles` (#220)."""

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
from shared.src.generators import generate_pseudo_code_tree, prepare_store_on_host
from shared.src.report import fmt_ms, render_workspace_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import RepeatCyclesRowResult, run_repeat_cycles


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-workspace-lifecycle/repeat-cycles")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    base_dir = cache_root / "pseudo-tree-10k"
    generate_pseudo_code_tree(base_dir, file_count=10_000, seed=1)
    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()

    repeat_rows: list[RepeatCyclesRowResult] = []
    for c in build_cases():
        print(f"[repeat-cycles] running {c.case} ({c.cycles} cycles, keep_open={c.keep_open})...", flush=True)
        row = run_repeat_cycles(
            cli,
            identity,
            cleanup,
            suite="repeat-cycles",
            case=c.case,
            branch="lane",
            cycles=c.cycles,
            keep_open=c.keep_open,
            command_for_cycle=lambda i: f"echo 'cycle {i}' >> d000/f001.py",
            prepare_fn=lambda _cli, _tr, _s, _p, _pb=c.prep_budget_s: prepare_store_on_host(
                _cli, _tr, _s, _p, base_dir, branch="lane", move_to_machine=identity.machine, prep_budget_s=_pb
            ),
            budget_s=c.budget_s,
            backend=backend,
        )
        repeat_rows.append(row)
        print(
            f"[repeat-cycles] {c.case}: ok={row.ok} total M={fmt_ms(row.mount_ms)} "
            f"E={fmt_ms(row.exec_ms)} C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)}",
            flush=True,
        )

    host_end = capture_host_metrics()
    obs: list[str] = []
    for rr in repeat_rows:
        if rr.ok and len(rr.cycles) >= 20:
            c2, c20 = rr.cycles[1], rr.cycles[19]
            obs.append(
                f"{rr.case} cycle 20 vs cycle 2: Exec {fmt_ms(c20.exec_ms)} vs {fmt_ms(c2.exec_ms)} ms, "
                f"Commit {fmt_ms(c20.commit_ms)} vs {fmt_ms(c2.commit_ms)} ms"
                + (
                    f", Mount {fmt_ms(c20.mount_ms)} vs {fmt_ms(c2.mount_ms)} ms, "
                    f"Unmount {fmt_ms(c20.unmount_ms)} vs {fmt_ms(c2.unmount_ms)} ms."
                    if c20.mount_ms is not None
                    else "."
                )
            )
    if not obs:
        obs.append("No rows completed all 20 cycles; see Failed and unrun rows.")

    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "W1 declares a 25 s total budget for 20 open/edit/commit/close cycles; W2 uses a 15 s budget.",
    ]
    md = render_workspace_speed_report(
        batch="fs-workspace-lifecycle",
        suite="repeat-cycles",
        issue=220,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-workspace-lifecycle/repeat-cycles/src/run.py", args.env, args.store),
        rows=[],
        repeat_rows=repeat_rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "repeat-cycles", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "repeat-cycles", identity.layerfs_commit, {"rows": repeat_rows}, campaign=backend.campaign)
    print(f"[repeat-cycles] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
