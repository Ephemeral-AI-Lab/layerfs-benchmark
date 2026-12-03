#!/usr/bin/env python3
"""Runner entry point for `fs-workspace-lifecycle/concurrent-commits` (#220)."""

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
from shared.src.report import fmt_ms, fmt_ratio, render_workspace_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import ConcurrentCommitsRowResult, run_concurrent_commits


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-workspace-lifecycle/concurrent-commits")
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

    conc_rows: list[ConcurrentCommitsRowResult] = []
    for c in build_cases():
        branches = [f"b{i}" for i in range(1, c.k + 1)]
        extra = [("alone", None), *[(b, None) for b in branches]]
        print(f"[concurrent-commits] running {c.case} (K={c.k})...", flush=True)
        row = run_concurrent_commits(
            cli,
            identity,
            cleanup,
            suite="concurrent-commits",
            case=c.case,
            k=c.k,
            branches=branches,
            alone_branch="alone",
            edit_cmd_fn=lambda b: f"echo 'edit on {b}' >> d000/f001.py",
            prepare_fn=lambda _cli, _tr, _s, _p, _eb=extra, _pb=c.prep_budget_s: prepare_store_on_host(
                _cli, _tr, _s, _p, base_dir, branch=None, extra_branches=_eb, move_to_machine=identity.machine, prep_budget_s=_pb
            ),
            budget_s=c.budget_s,
            backend=backend,
        )
        conc_rows.append(row)
        print(
            f"[concurrent-commits] K={c.k}: ok={row.ok} alone={fmt_ms(row.alone_ms)} "
            f"fastest={fmt_ms(row.fastest_ms)} slowest={fmt_ms(row.slowest_ms)} extra_ratio={fmt_ratio(row.extra_ratio)}",
            flush=True,
        )

    host_end = capture_host_metrics()
    obs: list[str] = []
    for cr in conc_rows:
        if cr.ok:
            obs.append(
                f"K={cr.k}: alone {fmt_ms(cr.alone_ms)} ms, fastest {fmt_ms(cr.fastest_ms)} ms, "
                f"slowest {fmt_ms(cr.slowest_ms)} ms, extra wait {fmt_ms(cr.extra_wait_ms)} ms ({fmt_ratio(cr.extra_ratio)} of one Commit)."
            )
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")

    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "Each K value runs on its own Store and Sandbox; K commit CLI calls are launched simultaneously behind a thread barrier.",
    ]
    md = render_workspace_speed_report(
        batch="fs-workspace-lifecycle",
        suite="concurrent-commits",
        issue=220,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-workspace-lifecycle/concurrent-commits/src/run.py", args.env, args.store),
        rows=[],
        concurrent_rows=conc_rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "concurrent-commits", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "concurrent-commits", identity.layerfs_commit, {"rows": conc_rows}, campaign=backend.campaign)
    print(f"[concurrent-commits] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
