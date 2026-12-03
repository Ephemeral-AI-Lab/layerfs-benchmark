#!/usr/bin/env python3
"""Runner entry point for `fs-basic/smallfile` (#223)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import socket
import subprocess
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import COMMON_FLAGS, build_cases, parse_smallfile_figures
from shared.src.cli import capture_host_metrics
from shared.src.store import add_store_arg, format_run_command, resolve_store_context
from shared.src.generators import prepare_store_on_host
from shared.src.report import fmt_ms, render_workspace_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import WorkspaceRowResult, run_workspace_one_shot


def _ensure_l01_input(cache_root: Path, image_tag: str) -> Path:
    host = socket.gethostname()
    dest = cache_root / f"smallfile-l01-{host}"
    marker = cache_root / f".smallfile-l01-{host}.ready"
    if not (marker.is_file() and (dest / "smallfile-data").is_dir()):
        (dest / "smallfile-data").mkdir(parents=True, exist_ok=True)
        cmd = (
            f"python3 /opt/layerfs-bench/smallfile/smallfile_cli.py "
            f"--operation create {COMMON_FLAGS} --top /out/smallfile-data"
        )
        subprocess.run(
            ["docker", "run", "--rm", "--network=none", "--hostname", host, "-v", f"{dest}:/out", image_tag, "sh", "-c", cmd],
            check=True,
            capture_output=True,
        )
        marker.write_text("ready\n", encoding="utf-8")
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-basic/smallfile")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    empty_dir = cache_root / "empty-dir"
    empty_dir.mkdir(parents=True, exist_ok=True)
    l01_dir = _ensure_l01_input(cache_root, identity.image_tag)

    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()
    rows: list[WorkspaceRowResult] = []

    for c in build_cases():
        src_dir = empty_dir if c.starts_empty else l01_dir
        print(f"[smallfile] running {c.case} ({c.operation})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="smallfile",
            case=c.case,
            size=c.operation,
            branch="lane",
            command=c.command,
            prepare_fn=lambda _cli, _tr, _s, _p, _dir=src_dir: prepare_store_on_host(
                _cli, _tr, _s, _p, _dir, branch="lane", move_to_machine=identity.machine, prep_budget_s=60.0
            ),
            budget_s=c.budget_s,
            backend=backend,
            tool_parser=parse_smallfile_figures,
        )
        rows.append(row)
        fig = ", ".join(f"{k}={v}" for k, v in row.tool_figures) if row.tool_figures else "n/a"
        print(
            f"[smallfile] {c.case} ({c.operation}): ok={row.ok} "
            f"M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)} ({fig})",
            flush=True,
        )

    host_end = capture_host_metrics()
    obs = [
        f"{r.case} ({r.size}): Exec {fmt_ms(r.exec_ms)} ms, Commit {fmt_ms(r.commit_ms)} ms"
        + (f", {r.tool_figures[0][1]}." if r.tool_figures else ".")
        for r in rows
        if r.ok
    ] or ["No rows succeeded; see Failed and unrun rows."]
    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "L02–L05 starting state generated once with the exact L01 `smallfile` create parameters and imported into each row's own fresh Store.",
    ]
    md = render_workspace_speed_report(
        batch="fs-basic",
        suite="smallfile",
        issue=223,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-basic/smallfile/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        include_tool_figures=True,
    )
    report_path = write_report(REPO_ROOT, args.date, "smallfile", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "smallfile", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[smallfile] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
