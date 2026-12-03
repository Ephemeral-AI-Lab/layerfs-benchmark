#!/usr/bin/env python3
"""Runner entry point for `fs-store-calls/branch-calls` (#222)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import BranchCallCase, EXPECTED_BY_CASE, build_cases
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
    parser = argparse.ArgumentParser(description="Run fs-store-calls/branch-calls")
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
        extra_branches = []
        for idx in range(1, c.branch_count + 1):
            gen = SeededEditGenerator(base_state.clone(), seed=idx)
            extra_branches.append((f"b{idx}", gen.next_commit_changes(5)))

        def _prep(_cli, _tr, _s, _p, _c: BranchCallCase = c, _eb=extra_branches):
            prep = prepare_store_on_host(
                _cli,
                _tr,
                _s,
                _p,
                base_dir,
                branch=None,
                extra_branches=_eb,
                move_to_machine=identity.machine,
                prep_budget_s=_c.prep_budget_s,
            )
            if _c.case == "B1":
                call_args = ["branch", "fork", f"{_s}/{_p}", "new", "main"]
            elif _c.case == "B3":
                call_args = ["branch", "publish", f"{_s}/{_p}", "b1"]
            elif _c.case == "B5":
                call_args = ["branch", "list", f"{_s}/{_p}"]
            elif _c.case == "B6":
                target = "b2" if _c.branch_count >= 2 else "b1"
                call_args = ["branch", "remove", f"{_s}/{_p}", target]
            else:  # B7
                call_args = ["branch", "get", f"{_s}/{_p}", "b1"]
            return prep, call_args, None

        print(f"[branch-calls] running {c.case} ({c.size_label})...", flush=True)
        row = run_store_call(
            cli,
            cleanup,
            suite="branch-calls",
            case=c.case,
            size=c.size_label,
            call_display=c.call_template,
            prepare_fn=_prep,
            paged=c.paged,
            budget_s=c.budget_s,
            backend=backend,
        )
        rows.append(row)
        print(f"[branch-calls] {c.case} ({c.size_label}): ok={row.ok} ms={fmt_ms(row.call_ms)} pages={row.pages}", flush=True)

    host_end = capture_host_metrics()
    by_case: dict[str, dict[str, StoreCallRowResult]] = {}
    for r in rows:
        if r.ok:
            by_case.setdefault(r.case, {})[r.size] = r
    obs: list[str] = []
    for cid in ("B1", "B3", "B5", "B6", "B7"):
        smap = by_case.get(cid, {})
        vals = [smap[s].call_ms if s in smap else None for s in ("N=1", "N=100", "N=1000")]
        if any(v is not None for v in vals):
            obs.append(
                f"{cid} across N=1/100/1000: {' / '.join(fmt_ms(v) for v in vals)} ms "
                f"(grows: {'yes' if grows_with_size(vals) else 'no'}; expected: {EXPECTED_BY_CASE[cid]})."
            )
    if not obs:
        obs.append("No rows succeeded; see Failed and unrun rows.")

    limitations = [
        f"Machine: {identity.machine_spec}; Store: {identity.store_spec}; all times are diagnostics with uncontrolled caches (INELIGIBLE).",
        "At N=1, B6 removes `b1` (only non-main branch present); at N=100 and N=1000, B6 removes `b2`. N=1000 declares up to 300 s preparation budget.",
    ]
    md = render_call_speed_report(
        batch="fs-store-calls",
        suite="branch-calls",
        issue=222,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-store-calls/branch-calls/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        size_axis_labels=["N=1", "N=100", "N=1000"],
        expected_by_case=EXPECTED_BY_CASE,
    )
    report_path = write_report(REPO_ROOT, args.date, "branch-calls", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "branch-calls", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[branch-calls] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
