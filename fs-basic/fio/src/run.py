#!/usr/bin/env python3
"""Runner entry point for `fs-basic/fio` (#223)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import build_cases, parse_fio_figures
from shared.src.cli import capture_host_metrics
from shared.src.store import add_store_arg, format_run_command, resolve_store_context
from shared.src.generators import (
    BIG_IV_HEX,
    BIG_KEY_HEX,
    generate_openssl_random_file,
    prepare_store_on_host,
)
from shared.src.report import fmt_ms, render_workspace_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import WorkspaceRowResult, run_workspace_one_shot


def _ensure_fio_input(cache_root: Path, seed_bytes: int) -> Path:
    if seed_bytes <= 0:
        dest = cache_root / "empty-dir"
        dest.mkdir(parents=True, exist_ok=True)
        return dest
    dest = cache_root / f"fio-seed-{seed_bytes}"
    target = dest / "fio.data"
    if not (target.is_file() and target.stat().st_size == seed_bytes):
        dest.mkdir(parents=True, exist_ok=True)
        generate_openssl_random_file(target, seed_bytes, key_hex=BIG_KEY_HEX, iv_hex=BIG_IV_HEX)
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-basic/fio")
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
        src_dir = _ensure_fio_input(cache_root, c.seed_bytes)
        print(f"[fio] running {c.case} ({c.size_label})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="fio",
            case=c.case,
            size=c.size_label,
            branch="lane",
            command=c.command,
            prepare_fn=lambda _cli, _tr, _s, _p, _dir=src_dir: prepare_store_on_host(
                _cli, _tr, _s, _p, _dir, branch="lane", move_to_machine=identity.machine, prep_budget_s=120.0
            ),
            budget_s=c.budget_s,
            backend=backend,
            tool_parser=parse_fio_figures,
        )
        rows.append(row)
        figs = ", ".join(f"{k}={v}" for k, v in row.tool_figures) if row.tool_figures else "n/a"
        print(
            f"[fio] {c.case}: ok={row.ok} M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} "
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
        "F02 and F04 start from committed 64 MiB / 8 MiB `fio.data` files imported into each row's own fresh Store.",
    ]
    md = render_workspace_speed_report(
        batch="fs-basic",
        suite="fio",
        issue=223,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-basic/fio/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        include_tool_figures=True,
    )
    report_path = write_report(REPO_ROOT, args.date, "fio", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "fio", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[fio] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
