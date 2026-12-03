#!/usr/bin/env python3
"""Runner entry point for `fs-basic/mdtest` (#223)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import build_cases, parse_mdtest_figures
from shared.src.cli import capture_host_metrics
from shared.src.store import add_store_arg, format_run_command, resolve_store_context
from shared.src.generators import prepare_store_on_host
from shared.src.report import fmt_ms, render_workspace_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import WorkspaceRowResult, run_workspace_one_shot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-basic/mdtest")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    empty_dir = Path(args.input_cache) / "empty-dir"
    empty_dir.mkdir(parents=True, exist_ok=True)

    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()
    rows: list[WorkspaceRowResult] = []

    for c in build_cases():
        print(f"[mdtest] running {c.case} ({c.size_label})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="mdtest",
            case=c.case,
            size=c.size_label,
            branch="lane",
            command=c.command,
            prepare_fn=lambda _cli, _tr, _s, _p: prepare_store_on_host(
                _cli, _tr, _s, _p, empty_dir, branch="lane", move_to_machine=identity.machine, prep_budget_s=25.0
            ),
            budget_s=c.budget_s,
            backend=backend,
            tool_parser=parse_mdtest_figures,
        )
        rows.append(row)
        figs = "; ".join(f"{k}={v}" for k, v in row.tool_figures) if row.tool_figures else "n/a"
        print(
            f"[mdtest] {c.case}: ok={row.ok} M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} "
            f"C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)} ({figs})",
            flush=True,
        )

    host_end = capture_host_metrics()
    obs = [
        f"{r.case} ({r.size}): Exec {fmt_ms(r.exec_ms)} ms, Commit {fmt_ms(r.commit_ms)} ms"
        + ("; " + ", ".join(f"{k}: {v}" for k, v in r.tool_figures) + "." if r.tool_figures else ".")
        for r in rows
        if r.ok
    ] or ["No rows succeeded; see Failed and unrun rows."]
    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "`OMPI_ALLOW_RUN_AS_ROOT=1` set for OpenMPI single-rank execution inside the Sandbox container.",
    ]
    md = render_workspace_speed_report(
        batch="fs-basic",
        suite="mdtest",
        issue=223,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-basic/mdtest/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        include_tool_figures=True,
    )
    report_path = write_report(REPO_ROOT, args.date, "mdtest", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "mdtest", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[mdtest] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
