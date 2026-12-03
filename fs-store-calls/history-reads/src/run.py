#!/usr/bin/env python3
"""Runner entry point for `fs-store-calls/history-reads` (#222)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import EXPECTED_BY_CASE, HistoryReadCase, build_cases
from shared.src.cli import capture_host_metrics
from shared.src.store import add_store_arg, format_run_command, resolve_store_context
from shared.src.generators import (
    SeededEditGenerator,
    generate_pseudo_code_tree,
    prepare_store_on_host,
)
from shared.src.report import (
    fmt_ms,
    grows_with_size,
    render_call_speed_report,
    save_local_evidence,
    write_report,
)
from shared.src.resources import CampaignCleanup
from shared.src.runner import StoreCallRowResult, run_store_call


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-store-calls/history-reads")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    base_dir = cache_root / "pseudo-tree-10k"
    base_state = generate_pseudo_code_tree(base_dir, file_count=10_000, seed=1)

    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()
    rows: list[StoreCallRowResult] = []

    for c in build_cases():
        gen = SeededEditGenerator(base_state.clone(), seed=1)
        commits_apply = [gen.next_commit_changes(5) for _ in range(c.depth)]
        hot_file = "/" + base_state.hot_file.lstrip("/")
        small_file = "/" + base_state.sample_small_file.lstrip("/")

        def _prep(
            _cli,
            _tr,
            _s,
            _p,
            _c: HistoryReadCase = c,
            _commits=commits_apply,
        ):
            prep = prepare_store_on_host(
                _cli,
                _tr,
                _s,
                _p,
                base_dir,
                branch="lane",
                commits_apply=_commits,
                move_to_machine=identity.machine,
                prep_budget_s=_c.prep_budget_s,
            )
            first = prep.first_commit or "main"
            if _c.case == "H3":
                call_args = ["commit", "list", f"{_s}/{_p}", "lane"]
            elif _c.case == "H4":
                call_args = ["commit", "diff", f"{_s}/{_p}", "lane", "--from", first]
            elif _c.case == "H5":
                call_args = ["file", "history", f"{_s}/{_p}", "lane", hot_file]
            elif _c.case == "H6":
                call_args = ["file", "read", f"{_s}/{_p}", "lane", small_file, "--at", first]
            elif _c.case == "H7":
                call_args = ["commit", "get", f"{_s}/{_p}", first]
            else:  # H8
                call_args = ["file", "blame", f"{_s}/{_p}", "lane", hot_file]
            return prep, call_args, None

        print(f"[history-reads] running {c.case} ({c.size_label})...", flush=True)
        row = run_store_call(
            cli,
            cleanup,
            suite="history-reads",
            case=c.case,
            size=c.size_label,
            call_display=c.call_template,
            prepare_fn=_prep,
            paged=c.paged,
            budget_s=c.budget_s,
            backend=backend,
        )
        rows.append(row)
        print(f"[history-reads] {c.case} ({c.size_label}): ok={row.ok} ms={fmt_ms(row.call_ms)} pages={row.pages}", flush=True)

    host_end = capture_host_metrics()
    by_case: dict[str, dict[str, StoreCallRowResult]] = {}
    for r in rows:
        if r.ok:
            by_case.setdefault(r.case, {})[r.size] = r
    obs: list[str] = []
    for cid in ("H3", "H4", "H5", "H6", "H7", "H8"):
        smap = by_case.get(cid, {})
        vals = [smap[s].call_ms if s in smap else None for s in ("D=10", "D=100", "D=1000")]
        if any(v is not None for v in vals):
            obs.append(
                f"{cid} across D=10/100/1000: {' / '.join(fmt_ms(v) for v in vals)} ms "
                f"(grows: {'yes' if grows_with_size(vals) else 'no'}; expected: {EXPECTED_BY_CASE[cid]})."
            )
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")

    limitations = [
        f"Machine: {identity.machine_spec}; Store: {identity.store_spec}; all times are diagnostics with uncontrolled caches (INELIGIBLE).",
        "D=1000 rows declare up to 300 s Store preparation budget before timed calls.",
    ]
    md = render_call_speed_report(
        batch="fs-store-calls",
        suite="history-reads",
        issue=222,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-store-calls/history-reads/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        size_axis_labels=["D=10", "D=100", "D=1000"],
        expected_by_case=EXPECTED_BY_CASE,
    )
    report_path = write_report(REPO_ROOT, args.date, "history-reads", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "history-reads", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[history-reads] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
