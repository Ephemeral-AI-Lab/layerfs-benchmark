"""Report renderers faithfully matching `result/templates/*.md` (#218-#223)."""

from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
from typing import Any

from .cli import HostMetrics, RunIdentity
from .resources import CampaignCleanup
from .runner import (
    ConcurrentCommitsRowResult,
    RepeatCyclesRowResult,
    StorageRowResult,
    StoreCallRowResult,
    WorkspaceRowResult,
)


def grows_with_size(values: list[float | None]) -> bool:
    """#218 growth rule: largest > 2x smallest AND (largest - smallest) > 5 ms."""
    valid = [v for v in values if v is not None]
    if len(valid) < 2:
        return False
    lo = min(valid)
    hi = max(valid)
    if lo <= 0:
        return hi > 5.0
    return (hi > 2.0 * lo) and ((hi - lo) > 5.0)


def fmt_ms(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.1f}"


def fmt_ratio(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.2f}×"


def fmt_mb(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.2f}"


def _fmt_opt_int(value: int | None) -> str:
    if value is None:
        return "null"
    return f"{value:,}"


_PG_SYNC_NOTE = (
    "PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's "
    "disk sync, whereas a SQLite `normal` Commit does not."
)
_PG_CALL_ROUTE_NOTE = (
    "Direct Store calls (`fs-store-calls`) on PostgreSQL go through the host worker on the CLI's computer, "
    "which keeps PostgreSQL sessions open between calls; on SQLite they go through the `docker` machine's "
    "worker. Those tables compare different routes."
)
_PG_STORAGE_NOTE = (
    "Store bytes are PostgreSQL database pages (`pg_database_size`) against a SQLite file: "
    "compare them as a direction only."
)


def _with_pg_notes(identity: RunIdentity, limitations: list[str], *, kind: str) -> list[str]:
    out = list(limitations)
    if identity.store_backend != "postgresql":
        return out
    notes = [_PG_SYNC_NOTE]
    if kind == "call":
        notes.append(_PG_CALL_ROUTE_NOTE)
    elif kind == "storage":
        notes.append(_PG_STORAGE_NOTE)
    for note in notes:
        if note not in out:
            out.append(note)
    return out


def _fmt_disk(start: HostMetrics, end: HostMetrics) -> str:
    d_start = f"{start.docker_free_gib:.1f}" if start.docker_free_gib is not None else "n/a"
    d_end = f"{end.docker_free_gib:.1f}" if end.docker_free_gib is not None else "n/a"
    return f"host {start.host_free_gb:.1f} GB → {end.host_free_gb:.1f} GB; Docker {d_start} GiB → {d_end} GiB"


def _fmt_wall(start: HostMetrics, end: HostMetrics) -> str:
    if start.monotonic_s is None or end.monotonic_s is None:
        return "not recorded"
    return (
        f"{end.monotonic_s - start.monotonic_s:.1f} s for the whole suite: every row's "
        "preparation, timed calls and cleanup"
    )


def _fmt_layerfs_row(identity: RunIdentity) -> str:
    return (
        f"`{identity.layerfs_commit}`; CLI `{identity.cli_sha256}`; "
        f"daemon `{identity.daemon_sha256}`; bundle `{identity.bundle_sha256}`; "
        f"`{identity.build_profile}` build"
    )


def _fmt_image_row(identity: RunIdentity) -> str:
    base = f"`{identity.image_tag}`, Id `{identity.image_id}`, recipe at `{identity.benchmark_commit}`"
    extras: list[str] = []
    if identity.image_fio_sha256:
        extras.append(f"`bin/fio` `{identity.image_fio_sha256}`")
    if identity.image_mdtest_sha256:
        extras.append(f"`bin/mdtest` `{identity.image_mdtest_sha256}`")
    if identity.image_packages_count is not None:
        extras.append(f"`PACKAGES` {identity.image_packages_count} pkgs")
    if identity.image_s1_bytes is not None:
        extras.append(f"`S1_BYTES` {identity.image_s1_bytes:,} B")
    return f"{base}; " + "; ".join(extras) if extras else base


def _fmt_machine_row(identity: RunIdentity) -> str:
    return identity.machine_spec


def _fmt_runner_commit(identity: RunIdentity) -> str:
    return identity.runner_commit or identity.benchmark_commit


def render_workspace_speed_report(
    *,
    batch: str,
    suite: str,
    issue: int,
    date_str: str,
    identity: RunIdentity,
    host_start: HostMetrics,
    host_end: HostMetrics,
    command_str: str,
    rows: list[WorkspaceRowResult],
    observations: list[str],
    limitations: list[str],
    cleanup: CampaignCleanup,
    size_axis_labels: list[str] | None = None,
    repeat_rows: list[RepeatCyclesRowResult] | None = None,
    concurrent_rows: list[ConcurrentCommitsRowResult] | None = None,
    include_tool_figures: bool = False,
) -> str:
    """Render a Workspace speed report matching `result/templates/workspace-speed.md`."""
    total = len(rows)
    failed_rows = [r for r in rows if not r.ok]
    ran = total - len(failed_rows)
    if repeat_rows is not None and not rows:
        total = len(repeat_rows)
        failed_rep = [r for r in repeat_rows if not r.ok]
        ran = total - len(failed_rep)
        outcome_line = (
            f"**{ran} of {total} rows ran; "
            f"{'none failed' if not failed_rep else f'{len(failed_rep)} failed'}; "
            f"all times are diagnostics.**"
        )
    elif concurrent_rows is not None and not rows:
        total = len(concurrent_rows)
        failed_conc = [r for r in concurrent_rows if not r.ok]
        ran = total - len(failed_conc)
        outcome_line = (
            f"**{ran} of {total} rows ran; "
            f"{'none failed' if not failed_conc else f'{len(failed_conc)} failed'}; "
            f"all times are diagnostics.**"
        )
    else:
        outcome_line = (
            f"**{ran} of {total} rows ran; "
            f"{'none failed' if not failed_rows else f'{len(failed_rows)} failed'}; "
            f"all times are diagnostics.**"
        )

    lines: list[str] = [
        f"# {suite} — {date_str}",
        "",
        outcome_line,
        "",
        "All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.",
        "",
        "## Run",
        "",
        "| Item | Value |",
        "| --- | --- |",
        f"| Suite | `{batch}` / `{suite}`, spec [layerfs-project#{issue}](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/{issue}) |",
        f"| LayerFS | {_fmt_layerfs_row(identity)} |",
        f"| Image | {_fmt_image_row(identity)} |",
        f"| Machine | {_fmt_machine_row(identity)} |",
        f"| Store | {identity.store_spec} |",
        f"| Host load | 1-minute load average {host_start.load_1m:.2f} → {host_end.load_1m:.2f} |",
        f"| Free disk | {_fmt_disk(host_start, host_end)} |",
        f"| Wall time | {_fmt_wall(host_start, host_end)} |",
        f"| Runner | `shared/` at `{_fmt_runner_commit(identity)}`; `{command_str}` |",
        "",
        "## Results",
        "",
        "Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.",
        "",
        "| Case | Size | Mount | Exec | Commit | Unmount |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]

    if rows:
        for r in rows:
            if not r.ok:
                lines.append(f"| {r.case} | {r.size} | failed | — | — | — |")
            else:
                lines.append(
                    f"| {r.case} | {r.size} | {fmt_ms(r.mount_ms)} | {fmt_ms(r.exec_ms)} | {fmt_ms(r.commit_ms)} | {fmt_ms(r.unmount_ms)} |"
                )
    elif repeat_rows:
        for r in repeat_rows:
            if not r.ok:
                lines.append(f"| {r.case} | {r.size} | failed | — | — | — |")
            else:
                lines.append(
                    f"| {r.case} | {r.size}, total | {fmt_ms(r.mount_ms)} | {fmt_ms(r.exec_ms)} | {fmt_ms(r.commit_ms)} | {fmt_ms(r.unmount_ms)} |"
                )
        lines.extend(
            [
                "",
                "Each time above is the sum over all cycles, not one call; the Cycles tables give each call.",
            ]
        )
    elif concurrent_rows:
        for r in concurrent_rows:
            if not r.ok:
                lines.append(f"| {r.case} | K={r.k} | failed | — | — | — |")
            else:
                lines.append(f"| {r.case} | K={r.k} | — | — | {fmt_ms(r.slowest_ms)} | — |")

    if size_axis_labels and rows:
        lines.extend(
            [
                "",
                "### By size",
                "",
                "A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.",
                "",
                "| Case | Phase | " + " | ".join(size_axis_labels) + " | Grows with size? |",
                "| --- | --- | " + " | ".join(["---:"] * len(size_axis_labels)) + " | --- |",
            ]
        )
        by_case: dict[str, dict[str, WorkspaceRowResult]] = {}
        for r in rows:
            by_case.setdefault(r.case, {})[r.size] = r
        for case_id, size_map in by_case.items():
            for phase_label, attr in (
                ("Mount", "mount_ms"),
                ("Exec", "exec_ms"),
                ("Commit", "commit_ms"),
                ("Unmount", "unmount_ms"),
            ):
                vals: list[float | None] = []
                for s_label in size_axis_labels:
                    rec = size_map.get(s_label)
                    vals.append(getattr(rec, attr) if (rec and rec.ok) else None)
                if all(v is None for v in vals):
                    continue
                grows = "yes" if grows_with_size(vals) else "no"
                cells = " | ".join(fmt_ms(v) for v in vals)
                lines.append(f"| {case_id} | {phase_label} | {cells} | {grows} |")

    if repeat_rows:
        lines.extend(["", "### Cycles"])
        for rr in repeat_rows:
            lines.extend(
                [
                    "",
                    f"#### {rr.case}",
                    "",
                    "| Cycle | Mount | Exec | Commit | Unmount |",
                    "| ---: | ---: | ---: | ---: | ---: |",
                ]
            )
            for ct in rr.cycles:
                lines.append(
                    f"| {ct.cycle} | {fmt_ms(ct.mount_ms)} | {fmt_ms(ct.exec_ms)} | {fmt_ms(ct.commit_ms)} | {fmt_ms(ct.unmount_ms)} |"
                )
            if len(rr.cycles) >= 20:
                c2, c20 = rr.cycles[1], rr.cycles[19]
                parts = []
                for lbl, attr in (("Mount", "mount_ms"), ("Exec", "exec_ms"), ("Commit", "commit_ms"), ("Unmount", "unmount_ms")):
                    v2, v20 = getattr(c2, attr), getattr(c20, attr)
                    if v2 is not None or v20 is not None:
                        parts.append(f"{lbl}: {fmt_ms(v20)} ms vs {fmt_ms(v2)} ms")
                lines.extend(["", f"Cycle 20 against cycle 2: {'; '.join(parts)}."])

    if concurrent_rows:
        lines.extend(
            [
                "",
                "### Concurrent Commits",
                "",
                "| K | One Commit alone | Fastest | Slowest | Slowest extra wait | Extra wait ÷ one Commit |",
                "| ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for cr in concurrent_rows:
            if not cr.ok:
                lines.append(f"| {cr.k} | failed | — | — | — | — |")
            else:
                lines.append(
                    f"| {cr.k} | {fmt_ms(cr.alone_ms)} | {fmt_ms(cr.fastest_ms)} | {fmt_ms(cr.slowest_ms)} | {fmt_ms(cr.extra_wait_ms)} | {fmt_ratio(cr.extra_ratio)} |"
                )

    if include_tool_figures:
        lines.extend(
            [
                "",
                "### Tool figures",
                "",
                "| Case | Figure | Value |",
                "| --- | --- | ---: |",
            ]
        )
        for r in rows:
            if r.ok and r.tool_figures:
                for fig_name, fig_val in r.tool_figures:
                    lines.append(f"| {r.case} | {fig_name} | {fig_val} |")

    lines.extend(["", "## Observations", ""])
    for obs in observations:
        lines.append(f"- {obs}")

    lines.extend(
        [
            "",
            "## Failed and unrun rows",
            "",
            "| Case | Size | Outcome | Reason |",
            "| --- | --- | --- | --- |",
        ]
    )
    all_failures: list[tuple[str, str, str, str]] = []
    for r in rows:
        if not r.ok:
            all_failures.append((r.case, r.size, r.outcome, r.reason))
    for rr in repeat_rows or []:
        if not rr.ok:
            all_failures.append((rr.case, rr.size, rr.outcome, rr.reason))
    for cr in concurrent_rows or []:
        if not cr.ok:
            all_failures.append((cr.case, f"K={cr.k}", cr.outcome, cr.reason))
    if not all_failures:
        lines.append("| none | — | — | — |")
    else:
        for case_id, sz, out, reason in all_failures:
            safe_reason = reason.replace("\n", " ").replace("|", "/")[:300]
            lines.append(f"| {case_id} | {sz} | {out} | {safe_reason} |")

    lines.extend(["", "## Limitations", ""])
    for lim in _with_pg_notes(identity, limitations, kind="workspace"):
        lines.append(f"- {lim}")

    lines.extend(["", "## Cleanup", "", cleanup.render(), ""])
    return "\n".join(lines)


def render_call_speed_report(
    *,
    batch: str,
    suite: str,
    issue: int,
    date_str: str,
    identity: RunIdentity,
    host_start: HostMetrics,
    host_end: HostMetrics,
    command_str: str,
    rows: list[StoreCallRowResult],
    observations: list[str],
    limitations: list[str],
    cleanup: CampaignCleanup,
    size_axis_labels: list[str] | None = None,
    expected_by_case: dict[str, str] | None = None,
    pairs: list[tuple[str, float | None, float | None, str]] | None = None,
) -> str:
    """Render a Store-call speed report matching `result/templates/call-speed.md`."""
    total = len(rows)
    failed = [r for r in rows if not r.ok]
    ran = total - len(failed)
    outcome_line = (
        f"**{ran} of {total} rows ran; "
        f"{'none failed' if not failed else f'{len(failed)} failed'}; "
        f"all times are diagnostics.**"
    )

    store_row = (
        identity.store_spec
        if identity.store_backend == "postgresql"
        else f"{identity.store_spec} ({_fmt_machine_row(identity)})"
    )
    lines: list[str] = [
        f"# {suite} — {date_str}",
        "",
        outcome_line,
        "",
        "All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.",
        "",
        "## Run",
        "",
        "| Item | Value |",
        "| --- | --- |",
        f"| Suite | `{batch}` / `{suite}`, spec [layerfs-project#{issue}](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/{issue}) |",
        f"| LayerFS | {_fmt_layerfs_row(identity)} |",
        f"| Store | {store_row} |",
        f"| Host load | 1-minute load average {host_start.load_1m:.2f} → {host_end.load_1m:.2f} |",
        f"| Free disk | {_fmt_disk(host_start, host_end)} |",
        f"| Wall time | {_fmt_wall(host_start, host_end)} |",
        f"| Runner | `shared/` at `{_fmt_runner_commit(identity)}`; `{command_str}` |",
        "",
        "## Results",
        "",
        "| Case | Call | Size | Call ms | Pages |",
        "| --- | --- | --- | ---: | ---: |",
    ]
    for r in rows:
        if not r.ok:
            lines.append(f"| {r.case} | `{r.call_display}` | {r.size} | failed | — |")
        else:
            lines.append(f"| {r.case} | `{r.call_display}` | {r.size} | {fmt_ms(r.call_ms)} | {r.pages} |")

    if size_axis_labels:
        lines.extend(
            [
                "",
                "### By size",
                "",
                "A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.",
                "",
                "| Case | " + " | ".join(size_axis_labels) + " | Grows with size? | Expected |",
                "| --- | " + " | ".join(["---:"] * len(size_axis_labels)) + " | --- | --- |",
            ]
        )
        by_case: dict[str, dict[str, StoreCallRowResult]] = {}
        for r in rows:
            by_case.setdefault(r.case, {})[r.size] = r
        for case_id, size_map in by_case.items():
            vals = [size_map[s].call_ms if (s in size_map and size_map[s].ok) else None for s in size_axis_labels]
            if sum(1 for v in vals if v is not None) < 2:
                continue
            grows = "yes" if grows_with_size(vals) else "no"
            exp = (expected_by_case or {}).get(case_id, "—")
            lines.append(f"| {case_id} | " + " | ".join(fmt_ms(v) for v in vals) + f" | {grows} | {exp} |")

    if pairs:
        lines.extend(
            [
                "",
                "### Pairs",
                "",
                "| Pair | First | Second | Ratio | What it shows |",
                "| --- | ---: | ---: | ---: | --- |",
            ]
        )
        for label, first_ms, second_ms, desc in pairs:
            ratio = (first_ms / second_ms) if (first_ms is not None and second_ms and second_ms > 0) else None
            lines.append(f"| {label} | {fmt_ms(first_ms)} | {fmt_ms(second_ms)} | {fmt_ratio(ratio)} | {desc} |")

    lines.extend(["", "## Observations", ""])
    for obs in observations:
        lines.append(f"- {obs}")

    lines.extend(
        [
            "",
            "## Failed and unrun rows",
            "",
            "| Case | Size | Outcome | Reason |",
            "| --- | --- | --- | --- |",
        ]
    )
    if not failed:
        lines.append("| none | — | — | — |")
    else:
        for r in failed:
            safe_reason = r.reason.replace("\n", " ").replace("|", "/")[:300]
            lines.append(f"| {r.case} | {r.size} | {r.outcome} | {safe_reason} |")

    lines.extend(["", "## Limitations", ""])
    for lim in _with_pg_notes(identity, limitations, kind="call"):
        lines.append(f"- {lim}")

    lines.extend(["", "## Cleanup", "", cleanup.render(), ""])
    return "\n".join(lines)


def render_storage_report(
    *,
    batch: str,
    suite: str,
    issue: int,
    date_str: str,
    identity: RunIdentity,
    host_start: HostMetrics,
    host_end: HostMetrics,
    command_str: str,
    rows: list[StorageRowResult],
    observations: list[str],
    limitations: list[str],
    cleanup: CampaignCleanup,
) -> str:
    """Render a storage report matching `result/templates/storage.md`."""
    total = len(rows)
    failed = [r for r in rows if not r.ok]
    ran = total - len(failed)
    outcome_line = f"**{ran} of {total} rows ran; {'none failed' if not failed else f'{len(failed)} failed'}.**"

    is_pg = identity.store_backend == "postgresql"
    store_line = (
        identity.store_spec
        if is_pg
        else "SQLite, `normal` profile, on this computer (file and init routes) or the `docker` machine (Workspace route), per the Route column"
    )
    size_source_note = (
        "Nothing is timed. Bytes come from `pg_database_size` (Store `size`), `store get --with stats`, and `commit list --detail`; the Store's own `dedupe` field is not used."
        if is_pg
        else "Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used."
    )
    stored_legend = (
        "- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (PostgreSQL `pg_database_size`)."
        if is_pg
        else "- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL)."
    )

    lines: list[str] = [
        f"# {suite} — {date_str}",
        "",
        outcome_line,
        "",
        size_source_note,
        "",
        "## Run",
        "",
        "| Item | Value |",
        "| --- | --- |",
        f"| Suite | `{batch}` / `{suite}`, spec [layerfs-project#{issue}](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/{issue}) |",
        f"| LayerFS | {_fmt_layerfs_row(identity)} |",
        f"| Image | {_fmt_image_row(identity)} |",
        f"| Machine | {_fmt_machine_row(identity)} |",
        f"| Store | {store_line} |",
        f"| Host load | 1-minute load average {host_start.load_1m:.2f} → {host_end.load_1m:.2f} |",
        f"| Free disk | {_fmt_disk(host_start, host_end)} |",
        f"| Wall time | {_fmt_wall(host_start, host_end)} |",
        f"| Runner | `shared/` at `{_fmt_runner_commit(identity)}`; `{command_str}` |",
        "",
        "## Headline",
        "",
        "| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for r in rows:
        if not r.ok:
            lines.append(f"| {r.case} | {r.route} | {r.commits} | failed | — | — | — | — | — |")
        else:
            wfu = f"{r.whole_file_unique_b:,}" if r.whole_file_unique_b is not None else "—"
            lines.append(
                f"| {r.case} | {r.route} | {r.commits} | {fmt_mb(r.raw_mb)} | {fmt_mb(r.stored_mb)} | {fmt_ratio(r.raw_over_stored)} | {fmt_ratio(r.dedup_x)} | {fmt_ratio(r.compression_x)} | {wfu} |"
            )

    lines.extend(
        [
            "",
            stored_legend,
            "- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.",
            "- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.",
            "",
            "### Per Commit",
        ]
    )

    for r in rows:
        if not r.ok or not r.per_commit:
            continue
        lines.extend(
            [
                "",
                f"#### {r.case}",
                "",
                "| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |",
                "| ---: | --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for c in r.per_commit:
            lines.append(
                f"| {c.index} | {c.via} | {c.size_b:,} | {c.new_canonical_b:,} | {c.new_stored_b:,} | {c.new_metadata_b:,} | {c.store_size_after_b:,} |"
            )

    compact_rows = [r for r in rows if r.ok and r.compact is not None]
    if compact_rows:
        lines.extend(["", "### Compact"])
        for r in compact_rows:
            assert r.compact is not None
            cp = r.compact
            lines.extend(
                [
                    "",
                    f"#### {r.case}",
                    "",
                    "| Item | Before | After |",
                    "| --- | ---: | ---: |",
                    f"| Store `size` B | {cp.before_store_size_b:,} | {cp.after_store_size_b:,} |",
                    f"| `stored_bytes` | {cp.before_stored_b:,} | {cp.after_stored_b:,} |",
                    f"| Branches | {cp.before_branches} | {cp.after_branches} |",
                    "",
                    f"`store compact` answer: `freed_bytes` {cp.freed_bytes:,}, `dead_bytes` {cp.dead_bytes:,}, `reusable_bytes` {_fmt_opt_int(cp.reusable_bytes)}, `peak_temp_bytes` {_fmt_opt_int(cp.peak_temp_bytes)}, `residue_bytes` {_fmt_opt_int(cp.residue_bytes)}, `zero_reasons` `{cp.zero_reasons}`.",
                ]
            )

    lines.extend(["", "## Observations", ""])
    for obs in observations:
        lines.append(f"- {obs}")

    lines.extend(
        [
            "",
            "## Failed and unrun rows",
            "",
            "| Case | Size | Outcome | Reason |",
            "| --- | --- | --- | --- |",
        ]
    )
    if not failed:
        lines.append("| none | — | — | — |")
    else:
        for r in failed:
            safe_reason = r.reason.replace("\n", " ").replace("|", "/")[:300]
            lines.append(f"| {r.case} | — | {r.outcome} | {safe_reason} |")

    lines.extend(["", "## Limitations", ""])
    for lim in _with_pg_notes(identity, limitations, kind="storage"):
        lines.append(f"- {lim}")

    lines.extend(["", "## Cleanup", "", cleanup.render(), ""])
    return "\n".join(lines)


def write_report(
    repo_root: str | Path,
    date_str: str,
    suite: str,
    full_sha: str,
    markdown: str,
    *,
    campaign: str | None = None,
) -> Path:
    """Write `result/<date>/<suite>/<full-sha>/[<campaign>/]report.md`."""
    base = Path(repo_root) / "result" / date_str / suite / full_sha
    dest = (base / campaign / "report.md") if campaign else (base / "report.md")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(markdown, encoding="utf-8", newline="\n")
    return dest


def save_local_evidence(
    repo_root: str | Path,
    date_str: str,
    suite: str,
    full_sha: str,
    payload: Any,
    *,
    campaign: str | None = None,
) -> Path:
    """Persist detailed receipts/raw rows under ignored `.benchmark/runs/`."""
    base = Path(repo_root) / ".benchmark" / "runs" / date_str / suite / full_sha
    dest = (base / campaign / "evidence.json") if campaign else (base / "evidence.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    def _default(obj: Any) -> Any:
        if hasattr(obj, "__dataclass_fields__"):
            return asdict(obj)
        return str(obj)
    dest.write_text(json.dumps(payload, indent=2, default=_default) + "\n", encoding="utf-8")
    return dest
