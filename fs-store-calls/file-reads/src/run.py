#!/usr/bin/env python3
"""Runner entry point for `fs-store-calls/file-reads` (#222)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import EXPECTED_BY_CASE, FileReadCase, build_cases
from shared.src.cli import capture_host_metrics
from shared.src.store import add_store_arg, format_run_command, resolve_store_context
from shared.src.generators import GREP_WORD, generate_pseudo_code_tree, prepare_store_on_host
from shared.src.report import (
    fmt_ms,
    grows_with_size,
    render_call_speed_report,
    save_local_evidence,
    write_report,
)
from shared.src.resources import CampaignCleanup
from shared.src.runner import StoreCallRowResult, run_store_call


def _ensure_tree(cache_root: Path, count: int, include_big: bool) -> Path:
    suffix = f"{count}{'-big' if include_big else ''}"
    dest = cache_root / f"fr-tree-{suffix}"
    marker = cache_root / f".fr-tree-{suffix}.ready"
    if not (marker.is_file() and dest.is_dir()):
        generate_pseudo_code_tree(dest, file_count=count, seed=1, include_big_txt=include_big)
        marker.write_text(f"{suffix}\n", encoding="utf-8")
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-store-calls/file-reads")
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
    rows: list[StoreCallRowResult] = []

    for c in build_cases():
        src_dir = _ensure_tree(cache_root, c.file_count, c.include_big_txt)

        def _prep(_cli, _tr, _s, _p, _c: FileReadCase = c, _dir: Path = src_dir):
            prep = prepare_store_on_host(
                _cli,
                _tr,
                _s,
                _p,
                _dir,
                branch="lane",
                move_to_machine=identity.machine,
                prep_budget_s=_c.prep_budget_s,
            )
            if _c.case == "FR1":
                call_args = ["file", "read", f"{_s}/{_p}", "lane", "/d000/f001.py"]
            elif _c.case == "FR2":
                call_args = ["file", "read", f"{_s}/{_p}", "lane", "/big.txt"]
            elif _c.case == "FR3":
                call_args = ["file", "stat", f"{_s}/{_p}", "lane", "/d000/f001.py"]
            elif _c.case == "FR4":
                call_args = ["file", "list", f"{_s}/{_p}", "lane", "/d000"]
            elif _c.case == "FR5":
                call_args = ["file", "glob", f"{_s}/{_p}", "lane", "**/*"]
            else:  # FR6
                call_args = ["file", "grep", f"{_s}/{_p}", "lane", GREP_WORD]
            return prep, call_args, None

        print(f"[file-reads] running {c.case} ({c.size_label})...", flush=True)
        row = run_store_call(
            cli,
            cleanup,
            suite="file-reads",
            case=c.case,
            size=c.size_label,
            call_display=c.call_display,
            prepare_fn=_prep,
            paged=c.paged,
            budget_s=c.budget_s,
            backend=backend,
        )
        rows.append(row)
        print(f"[file-reads] {c.case} ({c.size_label}): ok={row.ok} ms={fmt_ms(row.call_ms)} pages={row.pages}", flush=True)

    host_end = capture_host_metrics()
    by_key = {(r.case, r.size): r for r in rows if r.ok}
    fr1 = by_key.get(("FR1", "10k"))
    fr2 = by_key.get(("FR2", "10k"))
    pairs = [
        (
            "FR1 / FR2",
            fr1.call_ms if fr1 else None,
            fr2.call_ms if fr2 else None,
            "a window of a 100 MiB file against a small file",
        )
    ]

    obs: list[str] = []
    if fr1 and fr2:
        obs.append(f"FR2 (`big.txt` 2,000-line window) {fmt_ms(fr2.call_ms)} ms vs FR1 (small file) {fmt_ms(fr1.call_ms)} ms.")
    for cid in ("FR5", "FR6"):
        vals = [by_key[(cid, s)].call_ms if (cid, s) in by_key else None for s in ("1k", "10k", "100k")]
        if any(v is not None for v in vals):
            obs.append(f"{cid} across 1k/10k/100k: {' / '.join(fmt_ms(v) for v in vals)} ms (grows: {'yes' if grows_with_size(vals) else 'no'}).")
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")

    limitations = [
        f"Machine: {identity.machine_spec}; Store: {identity.store_spec}; all times are diagnostics with uncontrolled caches (INELIGIBLE).",
        "100k rows declare up to 300 s Store preparation budget before timed calls.",
    ]
    md = render_call_speed_report(
        batch="fs-store-calls",
        suite="file-reads",
        issue=222,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-store-calls/file-reads/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        size_axis_labels=["1k", "10k", "100k"],
        expected_by_case=EXPECTED_BY_CASE,
        pairs=pairs,
    )
    report_path = write_report(REPO_ROOT, args.date, "file-reads", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "file-reads", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[file-reads] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
