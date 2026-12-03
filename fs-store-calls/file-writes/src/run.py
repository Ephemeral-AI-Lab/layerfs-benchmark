#!/usr/bin/env python3
"""Runner entry point for `fs-store-calls/file-writes` (#222)."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import FileWriteCase, build_cases
from shared.src.cli import capture_host_metrics
from shared.src.store import add_store_arg, format_run_command, resolve_store_context
from shared.src.generators import PseudoTreeState, generate_pseudo_code_tree, prepare_store_on_host
from shared.src.report import fmt_ms, render_call_speed_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup
from shared.src.runner import StoreCallRowResult, run_store_call


def _ensure_fw_tree(cache_root: Path) -> tuple[Path, PseudoTreeState]:
    dest = cache_root / "fw-tree-10k-big-bulk"
    state = generate_pseudo_code_tree(
        dest,
        file_count=10_000,
        seed=1,
        include_big_txt=True,
        include_bulk=True,
    )
    return dest, state


def _build_fw10_changes(state: PseudoTreeState) -> list[dict[str, str]]:
    """100 changes: 60 edit, 20 write, 10 rm, 10 mv (all leading `/`)."""
    editable = [p for p, info in sorted(state.files.items()) if info.lines is not None]
    changes: list[dict[str, str]] = []
    # 60 edits on editable[0..59]
    for p in editable[:60]:
        info = state.files[p]
        assert info.lines
        old_line = info.lines[0]
        changes.append(
            {
                "op": "edit",
                "path": f"/{p}",
                "old_string": old_line,
                "new_string": f"{old_line}  # fw10_edited",
            }
        )
    # 20 writes (new files)
    for i in range(20):
        changes.append(
            {
                "op": "write",
                "path": f"/d000/fw10_new_{i:02d}.py",
                "content": f"fw10_new_val = {i}\n" * 32,
            }
        )
    # 10 rm on editable[60..69]
    for p in editable[60:70]:
        changes.append({"op": "rm", "path": f"/{p}"})
    # 10 mv on editable[70..79]
    for idx, p in enumerate(editable[70:80]):
        changes.append({"op": "mv", "from": f"/{p}", "to": f"/d000/fw10_mv_{idx:02d}.py"})
    return changes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-store-calls/file-writes")
    parser.add_argument("--env", required=True, help="Path to campaign env.json")
    parser.add_argument("--date", default=date.today().isoformat(), help="Report date YYYY-MM-DD")
    parser.add_argument("--input-cache", default="/tmp/layerfs-bench-inputs", help="Read-only closed input cache dir")
    add_store_arg(parser)
    args = parser.parse_args(argv)

    cli, identity, backend = resolve_store_context(args.env, args.store)
    cache_root = Path(args.input_cache)
    cache_root.mkdir(parents=True, exist_ok=True)
    src_dir, state = _ensure_fw_tree(cache_root)
    small_info = state.files[state.sample_small_file]
    assert small_info.lines
    small_old = small_info.lines[0]
    small_new = f"{small_old}  # fw2_edited"
    big_old = state.big_file_anchor_line or "big_line_00000010 = anchor_token_for_layerfs_edit_benchmark_v2"
    big_new = f"{big_old}_fw3_edited"
    deep50 = "/" + "/".join(f"p{i}" for i in range(1, 51))
    fw10_changes = _build_fw10_changes(state)

    cleanup = CampaignCleanup()
    host_start = capture_host_metrics()
    rows: list[StoreCallRowResult] = []

    with tempfile.TemporaryDirectory(prefix="lfs-fw10-") as td:
        fw10_file = Path(td) / "changes.json"
        fw10_file.write_text(json.dumps(fw10_changes), encoding="utf-8")

        for c in build_cases():
            def _prep(_cli, _tr, _s, _p, _c: FileWriteCase = c):
                prep = prepare_store_on_host(
                    _cli,
                    _tr,
                    _s,
                    _p,
                    src_dir,
                    branch="lane",
                    move_to_machine=identity.machine,
                    prep_budget_s=_c.prep_budget_s,
                )
                stdin_b: bytes | None = None
                if _c.case == "FW1":
                    call_args = ["file", "write", f"{_s}/{_p}", "lane", "/new.txt"]
                    stdin_b = ("fw1 line payload 0123456789abcdef\n" * 128).encode("utf-8")[:4096]
                elif _c.case == "FW2":
                    call_args = [
                        "file",
                        "edit",
                        f"{_s}/{_p}",
                        "lane",
                        f"/{state.sample_small_file}",
                        "--old-string",
                        small_old,
                        "--new-string",
                        small_new,
                    ]
                elif _c.case == "FW3":
                    call_args = [
                        "file",
                        "edit",
                        f"{_s}/{_p}",
                        "lane",
                        "/big.txt",
                        "--old-string",
                        big_old,
                        "--new-string",
                        big_new,
                    ]
                elif _c.case == "FW4":
                    call_args = ["file", "rm", f"{_s}/{_p}", "lane", f"/{state.sample_small_file}"]
                elif _c.case == "FW5":
                    call_args = ["file", "rm", f"{_s}/{_p}", "lane", "/bulk", "--recursive"]
                elif _c.case == "FW6":
                    call_args = ["file", "mkdir", f"{_s}/{_p}", "lane", deep50]
                elif _c.case == "FW7":
                    call_args = ["file", "mv", f"{_s}/{_p}", "lane", f"/{state.sample_small_file}", "/d000/f001_moved.py"]
                elif _c.case == "FW8":
                    call_args = ["file", "mv", f"{_s}/{_p}", "lane", "/bulk", "/bulk2"]
                elif _c.case == "FW9":
                    call_args = ["file", "cp", f"{_s}/{_p}", "lane", "/bulk", "/bulk3"]
                else:  # FW10
                    call_args = ["file", "apply", f"{_s}/{_p}", "lane", "--from", str(fw10_file)]
                return prep, call_args, stdin_b

            print(f"[file-writes] running {c.case}...", flush=True)
            row = run_store_call(
                cli,
                cleanup,
                suite="file-writes",
                case=c.case,
                size=c.size_label,
                call_display=c.call_display,
                prepare_fn=_prep,
                paged=False,
                budget_s=c.budget_s,
                backend=backend,
            )
            rows.append(row)
            print(f"[file-writes] {c.case}: ok={row.ok} ms={fmt_ms(row.call_ms)}", flush=True)

    host_end = capture_host_metrics()
    by_case = {r.case: r for r in rows if r.ok}

    def _ms(cid: str) -> float | None:
        return by_case[cid].call_ms if cid in by_case else None

    pairs = [
        ("FW2 / FW3", _ms("FW2"), _ms("FW3"), "an edit in a 100 MiB file against one in a small file"),
        ("FW4 / FW5", _ms("FW4"), _ms("FW5"), "removing a 1,000-file folder against one file"),
        ("FW7 / FW8", _ms("FW7"), _ms("FW8"), "moving a 1,000-file folder against one file"),
    ]
    def _ratio_text(num: float | None, den: float | None) -> str:
        if num is not None and den and den > 0:
            return f" ({num / den:.2f}×)"
        return ""

    obs = [
        f"FW3 (100 MiB `big.txt` edit) {fmt_ms(_ms('FW3'))} ms vs FW2 (small file edit) {fmt_ms(_ms('FW2'))} ms{_ratio_text(_ms('FW3'), _ms('FW2'))}.",
        f"1,000-file `bulk/` operations: FW5 (`rm --recursive`) {fmt_ms(_ms('FW5'))} ms vs FW4 (single `rm`) {fmt_ms(_ms('FW4'))} ms{_ratio_text(_ms('FW5'), _ms('FW4'))}; "
        f"FW8 (`mv`) {fmt_ms(_ms('FW8'))} ms vs FW7 {fmt_ms(_ms('FW7'))} ms{_ratio_text(_ms('FW8'), _ms('FW7'))}; FW9 (`cp`) {fmt_ms(_ms('FW9'))} ms.",
        f"FW10 (100-change `file apply`): {fmt_ms(_ms('FW10'))} ms; FW1 (4 KiB stdin `file write`): {fmt_ms(_ms('FW1'))} ms; FW6 (50-level `mkdir`): {fmt_ms(_ms('FW6'))} ms.",
    ]
    limitations = [
        f"Machine: {identity.machine_spec}; Store: {identity.store_spec}; all times are diagnostics with uncontrolled caches (INELIGIBLE).",
        "Every row starts from its own independent Store (`10k` tree + 100 MiB `big.txt` + 1,000-file `bulk/`) and writes on `lane`.",
    ]
    md = render_call_speed_report(
        batch="fs-store-calls",
        suite="file-writes",
        issue=222,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-store-calls/file-writes/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
        pairs=pairs,
    )
    report_path = write_report(REPO_ROOT, args.date, "file-writes", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "file-writes", identity.layerfs_commit, {"rows": rows}, campaign=backend.campaign)
    print(f"[file-writes] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
