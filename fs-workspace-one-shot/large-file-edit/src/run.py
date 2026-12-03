#!/usr/bin/env python3
"""Runner entry point for `fs-workspace-one-shot/large-file-edit` (#219)."""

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
    BIG_IV_HEX,
    BIG_KEY_HEX,
    PATCH_IV_HEX,
    PATCH_KEY_HEX,
    generate_openssl_random_file,
    prepare_store_on_host,
)
from shared.src.report import fmt_ms, render_workspace_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import WorkspaceRowResult, run_workspace_one_shot


def _ensure_input_dir(cache_root: Path, size_bytes: int) -> Path:
    dest = cache_root / f"large-file-{size_bytes}"
    big = dest / "big"
    patch = dest / "patch"
    if not (big.is_file() and big.stat().st_size == size_bytes and patch.is_file() and patch.stat().st_size == 4096):
        dest.mkdir(parents=True, exist_ok=True)
        generate_openssl_random_file(big, size_bytes, key_hex=BIG_KEY_HEX, iv_hex=BIG_IV_HEX)
        generate_openssl_random_file(patch, 4096, key_hex=PATCH_KEY_HEX, iv_hex=PATCH_IV_HEX)
    return dest


def _summarize_observations(rows: list[WorkspaceRowResult]) -> list[str]:
    by_key = {(r.case, r.size): r for r in rows if r.ok}
    obs: list[str] = []
    for cid in ("E1", "E2", "E5"):
        r1 = by_key.get((cid, "1 MiB"))
        r100 = by_key.get((cid, "100 MiB"))
        if r1 and r100:
            obs.append(
                f"{cid} Commit: 1 MiB {fmt_ms(r1.commit_ms)} ms vs 100 MiB {fmt_ms(r100.commit_ms)} ms "
                f"(Exec: {fmt_ms(r1.exec_ms)} ms vs {fmt_ms(r100.exec_ms)} ms)."
            )
    for cid in ("E3", "E4"):
        r1 = by_key.get((cid, "1 MiB"))
        r100 = by_key.get((cid, "100 MiB"))
        if r1 and r100:
            obs.append(
                f"{cid} full-file editor save Exec: 1 MiB {fmt_ms(r1.exec_ms)} ms vs 100 MiB {fmt_ms(r100.exec_ms)} ms "
                f"(Commit: {fmt_ms(r1.commit_ms)} ms vs {fmt_ms(r100.commit_ms)} ms)."
            )
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")
    return obs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-workspace-one-shot/large-file-edit")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()

    cases = build_cases()
    rows: list[WorkspaceRowResult] = []
    for c in cases:
        input_dir = _ensure_input_dir(cache_root, c.size_bytes)
        print(f"[large-file-edit] running {c.case} ({c.size_label})...", flush=True)
        row = run_workspace_one_shot(
            cli,
            identity,
            cleanup,
            suite="large-file-edit",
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
            f"[large-file-edit] {c.case} ({c.size_label}): ok={row.ok} "
            f"M={fmt_ms(row.mount_ms)} E={fmt_ms(row.exec_ms)} C={fmt_ms(row.commit_ms)} U={fmt_ms(row.unmount_ms)}",
            flush=True,
        )

    host_end = capture_host_metrics()
    limitations = [
        f"Machine: {identity.machine_spec} (`{identity.image_tag}` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).",
        "One sample per row, executed serially on independent per-row Stores; read-only input folders (`big` + `patch`) reused before `project init`.",
    ]
    md = render_workspace_speed_report(
        batch="fs-workspace-one-shot",
        suite="large-file-edit",
        issue=219,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-workspace-one-shot/large-file-edit/src/run.py", args.env, args.store),
        rows=rows,
        observations=_summarize_observations(rows),
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "large-file-edit", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "large-file-edit", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[large-file-edit] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
