"""Execution primitives for all five benchmark row shapes (#218-#223).

Row shapes:
1. One-shot Workspace speed (`run_workspace_one_shot`): Mount, Exec, Commit, Unmount.
2. Repeated cycles (`run_repeat_cycles`): W1 (20x open/edit/commit/close), W2 (1 open, 20x edit/commit).
3. Concurrent Commits (`run_concurrent_commits`): W3 (K Workspaces committing simultaneously).
4. Single Store call (`run_store_call`): fs-store-calls (no Sandbox, paged list support).
5. Storage bytes (`collect_store_stats`, `collect_commits_detail`, `compute_storage_headline`): fs-storage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import threading
import time
from typing import Any, Callable

from .cli import CallResult, LayerFSCLI, RunIdentity
from .generators import PrepResult
from .resources import CampaignCleanup, ResourceTracker, make_row_names
from .store import StoreBackend


@dataclass
class WorkspaceRowResult:
    """Result of one Workspace speed row."""

    case: str
    size: str
    ok: bool
    mount_ms: float | None = None
    exec_ms: float | None = None
    commit_ms: float | None = None
    unmount_ms: float | None = None
    prep_ms: float = 0.0
    outcome: str = "ok"
    reason: str = ""
    tool_figures: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class CycleTiming:
    """One cycle's four phase timings (ms); unused phases are None."""

    cycle: int
    mount_ms: float | None = None
    exec_ms: float | None = None
    commit_ms: float | None = None
    unmount_ms: float | None = None


@dataclass
class RepeatCyclesRowResult:
    """Result of one `repeat-cycles` row (W1 or W2)."""

    case: str
    size: str
    ok: bool
    cycles: list[CycleTiming] = field(default_factory=list)
    mount_ms: float | None = None
    exec_ms: float | None = None
    commit_ms: float | None = None
    unmount_ms: float | None = None
    prep_ms: float = 0.0
    outcome: str = "ok"
    reason: str = ""


@dataclass
class ConcurrentCommitsRowResult:
    """Result of one `concurrent-commits` row (W3 at K)."""

    case: str
    k: int
    ok: bool
    alone_ms: float | None = None
    commit_times_ms: list[float] = field(default_factory=list)
    fastest_ms: float | None = None
    slowest_ms: float | None = None
    extra_wait_ms: float | None = None
    extra_ratio: float | None = None
    prep_ms: float = 0.0
    outcome: str = "ok"
    reason: str = ""


@dataclass
class StoreCallRowResult:
    """Result of one `fs-store-calls` row."""

    case: str
    call_display: str
    size: str
    ok: bool
    call_ms: float | None = None
    pages: int = 1
    prep_ms: float = 0.0
    outcome: str = "ok"
    reason: str = ""


@dataclass
class StorageCommitEntry:
    """One row of the fs-storage Per Commit table."""

    index: int
    via: str
    size_b: int
    new_canonical_b: int
    new_stored_b: int
    new_metadata_b: int
    store_size_after_b: int


@dataclass
class StorageCompactInfo:
    """Before/after and `store compact --detail` metrics for R1/R2."""

    before_store_size_b: int
    after_store_size_b: int
    before_stored_b: int
    after_stored_b: int
    before_branches: int
    after_branches: int
    freed_bytes: int
    dead_bytes: int
    reusable_bytes: int | None
    peak_temp_bytes: int | None
    residue_bytes: int | None
    zero_reasons: Any


@dataclass
class StorageRowResult:
    """Result of one `fs-storage` row."""

    case: str
    route: str
    commits: int
    ok: bool
    raw_mb: float | None = None
    stored_mb: float | None = None
    raw_over_stored: float | None = None
    dedup_x: float | None = None
    compression_x: float | None = None
    whole_file_unique_b: int | None = None
    per_commit: list[StorageCommitEntry] = field(default_factory=list)
    compact: StorageCompactInfo | None = None
    outcome: str = "ok"
    reason: str = ""


def _parse_workspace_handle(res: CallResult) -> str | None:
    if isinstance(res.data, dict):
        ws = res.data.get("workspace")
        if isinstance(ws, str) and ws:
            return ws
    return None


def run_workspace_one_shot(
    cli: LayerFSCLI,
    identity: RunIdentity,
    cleanup_agg: CampaignCleanup,
    *,
    suite: str,
    case: str,
    size: str,
    branch: str,
    command: str | None,
    prepare_fn: Callable[[LayerFSCLI, ResourceTracker, str, str], PrepResult],
    budget_s: float = 15.0,
    run_commit: bool = True,
    tool_parser: Callable[[str, str], list[tuple[str, str]]] | None = None,
    backend: StoreBackend | None = None,
) -> WorkspaceRowResult:
    """Run one Sandbox -> Mount -> Exec -> Commit -> Unmount row on its own Store."""
    store, project, sandbox = make_row_names(suite, case, size)
    tracker = ResourceTracker(backend=backend)
    row_label = f"{case}/{size}" if size and size != "—" else case
    prep_ms = 0.0

    try:
        prep = prepare_fn(cli, tracker, store, project)
        prep_ms = prep.duration_ms
        if not prep.ok:
            return WorkspaceRowResult(
                case=case,
                size=size,
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason=f"prep failed: {prep.error}",
            )

        sb_res = cli.call(
            ["sandbox", "create", sandbox, "--machine", identity.machine, "--image", identity.image_tag],
            timeout_s=60.0,
        )
        if not sb_res.ok:
            return WorkspaceRowResult(
                case=case,
                size=size,
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {sb_res.returncode}",
                reason=f"sandbox create: {sb_res.error}",
            )
        tracker.add_sandbox(sandbox)

        # 1. Mount (timed)
        m_res = cli.call(
            ["workspace", "mount", f"{store}/{project}", branch, "--sandbox", sandbox],
            timeout_s=budget_s,
        )
        if not m_res.ok:
            return WorkspaceRowResult(
                case=case,
                size=size,
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {m_res.returncode}",
                reason=f"workspace mount: {m_res.error}",
            )
        ws_handle = _parse_workspace_handle(m_res)
        if not ws_handle:
            return WorkspaceRowResult(
                case=case,
                size=size,
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason="workspace mount answer missing `workspace` handle",
            )
        tracker.add_workspace(ws_handle)
        mount_ms = m_res.duration_ms

        # 2. Exec (timed)
        exec_ms: float | None = None
        tool_figures: list[tuple[str, str]] = []
        if command is not None:
            e_res = cli.exec_in_workspace(ws_handle, command, timeout_s=budget_s)
            if not e_res.ok:
                return WorkspaceRowResult(
                    case=case,
                    size=size,
                    ok=False,
                    prep_ms=prep_ms,
                    outcome=f"failed: exit {e_res.exit_code if e_res.exit_code is not None else e_res.call.returncode}",
                    reason=f"workspace exec: {e_res.error}",
                )
            exec_ms = e_res.duration_ms
            if tool_parser is not None:
                tool_figures = tool_parser(e_res.stdout, e_res.stderr)

        # 3. Commit (timed)
        commit_ms: float | None = None
        if run_commit:
            c_res = cli.call(["workspace", "commit", ws_handle], timeout_s=budget_s)
            if not c_res.ok:
                return WorkspaceRowResult(
                    case=case,
                    size=size,
                    ok=False,
                    prep_ms=prep_ms,
                    outcome=f"failed: exit {c_res.returncode}",
                    reason=f"workspace commit: {c_res.error}",
                )
            commit_ms = c_res.duration_ms

        # 4. Unmount (timed)
        u_res = cli.call(["workspace", "unmount", ws_handle], timeout_s=budget_s)
        if not u_res.ok:
            return WorkspaceRowResult(
                case=case,
                size=size,
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {u_res.returncode}",
                reason=f"workspace unmount: {u_res.error}",
            )
        tracker.remove_workspace_record(ws_handle)
        unmount_ms = u_res.duration_ms

        return WorkspaceRowResult(
            case=case,
            size=size,
            ok=True,
            mount_ms=mount_ms,
            exec_ms=exec_ms,
            commit_ms=commit_ms,
            unmount_ms=unmount_ms,
            prep_ms=prep_ms,
            tool_figures=tool_figures,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup_agg.record_tracker(row_label, tracker, recs)


def run_repeat_cycles(
    cli: LayerFSCLI,
    identity: RunIdentity,
    cleanup_agg: CampaignCleanup,
    *,
    suite: str,
    case: str,
    branch: str,
    cycles: int,
    keep_open: bool,
    command_for_cycle: Callable[[int], str],
    prepare_fn: Callable[[LayerFSCLI, ResourceTracker, str, str], PrepResult],
    budget_s: float = 15.0,
    backend: StoreBackend | None = None,
) -> RepeatCyclesRowResult:
    """Run W1 (mount/exec/commit/unmount per cycle) or W2 (kept open, exec/commit per cycle)."""
    store, project, sandbox = make_row_names(suite, case, f"c{cycles}")
    tracker = ResourceTracker(backend=backend)
    prep_ms = 0.0

    try:
        prep = prepare_fn(cli, tracker, store, project)
        prep_ms = prep.duration_ms
        if not prep.ok:
            return RepeatCyclesRowResult(
                case=case,
                size=f"{cycles} cycles",
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason=f"prep failed: {prep.error}",
            )

        sb_res = cli.call(
            ["sandbox", "create", sandbox, "--machine", identity.machine, "--image", identity.image_tag],
            timeout_s=60.0,
        )
        if not sb_res.ok:
            return RepeatCyclesRowResult(
                case=case,
                size=f"{cycles} cycles",
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {sb_res.returncode}",
                reason=f"sandbox create: {sb_res.error}",
            )
        tracker.add_sandbox(sandbox)

        timings: list[CycleTiming] = []
        deadline = time.monotonic() + budget_s

        if not keep_open:
            for c_idx in range(1, cycles + 1):
                rem = deadline - time.monotonic()
                if rem <= 0:
                    return RepeatCyclesRowResult(
                        case=case,
                        size=f"{cycles} cycles",
                        ok=False,
                        prep_ms=prep_ms,
                        outcome="failed",
                        reason=f"budget {budget_s:g}s exceeded before cycle {c_idx}",
                    )
                m_res = cli.call(
                    ["workspace", "mount", f"{store}/{project}", branch, "--sandbox", sandbox],
                    timeout_s=rem,
                )
                if not m_res.ok:
                    return RepeatCyclesRowResult(
                        case=case,
                        size=f"{cycles} cycles",
                        ok=False,
                        prep_ms=prep_ms,
                        outcome=f"failed: exit {m_res.returncode}",
                        reason=f"cycle {c_idx} mount: {m_res.error}",
                    )
                ws = _parse_workspace_handle(m_res)
                if not ws:
                    return RepeatCyclesRowResult(
                        case=case,
                        size=f"{cycles} cycles",
                        ok=False,
                        prep_ms=prep_ms,
                        outcome="failed",
                        reason=f"cycle {c_idx} mount missing handle",
                    )
                tracker.add_workspace(ws)

                rem = max(0.5, deadline - time.monotonic())
                e_res = cli.exec_in_workspace(ws, command_for_cycle(c_idx), timeout_s=rem)
                if not e_res.ok:
                    return RepeatCyclesRowResult(
                        case=case,
                        size=f"{cycles} cycles",
                        ok=False,
                        prep_ms=prep_ms,
                        outcome=f"failed: exit {e_res.exit_code if e_res.exit_code is not None else e_res.call.returncode}",
                        reason=f"cycle {c_idx} exec: {e_res.error}",
                    )

                rem = max(0.5, deadline - time.monotonic())
                c_res = cli.call(["workspace", "commit", ws], timeout_s=rem)
                if not c_res.ok:
                    return RepeatCyclesRowResult(
                        case=case,
                        size=f"{cycles} cycles",
                        ok=False,
                        prep_ms=prep_ms,
                        outcome=f"failed: exit {c_res.returncode}",
                        reason=f"cycle {c_idx} commit: {c_res.error}",
                    )

                rem = max(0.5, deadline - time.monotonic())
                u_res = cli.call(["workspace", "unmount", ws], timeout_s=rem)
                if not u_res.ok:
                    return RepeatCyclesRowResult(
                        case=case,
                        size=f"{cycles} cycles",
                        ok=False,
                        prep_ms=prep_ms,
                        outcome=f"failed: exit {u_res.returncode}",
                        reason=f"cycle {c_idx} unmount: {u_res.error}",
                    )
                tracker.remove_workspace_record(ws)
                timings.append(
                    CycleTiming(
                        cycle=c_idx,
                        mount_ms=m_res.duration_ms,
                        exec_ms=e_res.duration_ms,
                        commit_ms=c_res.duration_ms,
                        unmount_ms=u_res.duration_ms,
                    )
                )

            return RepeatCyclesRowResult(
                case=case,
                size=f"{cycles} cycles",
                ok=True,
                cycles=timings,
                mount_ms=sum(t.mount_ms or 0.0 for t in timings),
                exec_ms=sum(t.exec_ms or 0.0 for t in timings),
                commit_ms=sum(t.commit_ms or 0.0 for t in timings),
                unmount_ms=sum(t.unmount_ms or 0.0 for t in timings),
                prep_ms=prep_ms,
            )

        # W2: one Workspace kept open across all cycles
        m_res = cli.call(
            ["workspace", "mount", f"{store}/{project}", branch, "--sandbox", sandbox],
            timeout_s=budget_s,
        )
        if not m_res.ok:
            return RepeatCyclesRowResult(
                case=case,
                size=f"{cycles} cycles",
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {m_res.returncode}",
                reason=f"mount: {m_res.error}",
            )
        ws = _parse_workspace_handle(m_res)
        if not ws:
            return RepeatCyclesRowResult(
                case=case,
                size=f"{cycles} cycles",
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason="mount missing handle",
            )
        tracker.add_workspace(ws)

        for c_idx in range(1, cycles + 1):
            rem = deadline - time.monotonic()
            if rem <= 0:
                return RepeatCyclesRowResult(
                    case=case,
                    size=f"{cycles} cycles",
                    ok=False,
                    prep_ms=prep_ms,
                    outcome="failed",
                    reason=f"budget {budget_s:g}s exceeded before cycle {c_idx}",
                )
            e_res = cli.exec_in_workspace(ws, command_for_cycle(c_idx), timeout_s=rem)
            if not e_res.ok:
                return RepeatCyclesRowResult(
                    case=case,
                    size=f"{cycles} cycles",
                    ok=False,
                    prep_ms=prep_ms,
                    outcome=f"failed: exit {e_res.exit_code if e_res.exit_code is not None else e_res.call.returncode}",
                    reason=f"cycle {c_idx} exec: {e_res.error}",
                )
            rem = max(0.5, deadline - time.monotonic())
            c_res = cli.call(["workspace", "commit", ws], timeout_s=rem)
            if not c_res.ok:
                return RepeatCyclesRowResult(
                    case=case,
                    size=f"{cycles} cycles",
                    ok=False,
                    prep_ms=prep_ms,
                    outcome=f"failed: exit {c_res.returncode}",
                    reason=f"cycle {c_idx} commit: {c_res.error}",
                )
            timings.append(
                CycleTiming(
                    cycle=c_idx,
                    mount_ms=m_res.duration_ms if c_idx == 1 else None,
                    exec_ms=e_res.duration_ms,
                    commit_ms=c_res.duration_ms,
                    unmount_ms=None,
                )
            )

        u_res = cli.call(["workspace", "unmount", ws], timeout_s=max(5.0, deadline - time.monotonic()))
        if not u_res.ok:
            return RepeatCyclesRowResult(
                case=case,
                size=f"{cycles} cycles",
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {u_res.returncode}",
                reason=f"unmount: {u_res.error}",
            )
        tracker.remove_workspace_record(ws)
        if timings:
            timings[-1].unmount_ms = u_res.duration_ms

        return RepeatCyclesRowResult(
            case=case,
            size=f"{cycles} cycles",
            ok=True,
            cycles=timings,
            mount_ms=m_res.duration_ms,
            exec_ms=sum(t.exec_ms or 0.0 for t in timings),
            commit_ms=sum(t.commit_ms or 0.0 for t in timings),
            unmount_ms=u_res.duration_ms,
            prep_ms=prep_ms,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup_agg.record_tracker(case, tracker, recs)


def run_concurrent_commits(
    cli: LayerFSCLI,
    identity: RunIdentity,
    cleanup_agg: CampaignCleanup,
    *,
    suite: str,
    case: str,
    k: int,
    branches: list[str],
    alone_branch: str,
    edit_cmd_fn: Callable[[str], str],
    prepare_fn: Callable[[LayerFSCLI, ResourceTracker, str, str], PrepResult],
    budget_s: float = 15.0,
    backend: StoreBackend | None = None,
) -> ConcurrentCommitsRowResult:
    """Measure one Commit alone plus K Workspaces committing simultaneously."""
    store, project, sandbox = make_row_names(suite, case, f"k{k}")
    tracker = ResourceTracker(backend=backend)
    prep_ms = 0.0

    try:
        prep = prepare_fn(cli, tracker, store, project)
        prep_ms = prep.duration_ms
        if not prep.ok:
            return ConcurrentCommitsRowResult(
                case=case,
                k=k,
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason=f"prep failed: {prep.error}",
            )

        sb_res = cli.call(
            ["sandbox", "create", sandbox, "--machine", identity.machine, "--image", identity.image_tag],
            timeout_s=60.0,
        )
        if not sb_res.ok:
            return ConcurrentCommitsRowResult(
                case=case,
                k=k,
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {sb_res.returncode}",
                reason=f"sandbox create: {sb_res.error}",
            )
        tracker.add_sandbox(sandbox)

        # Measure One Commit alone on `alone_branch`
        m_alone = cli.call(
            ["workspace", "mount", f"{store}/{project}", alone_branch, "--sandbox", sandbox],
            timeout_s=budget_s,
        )
        if not m_alone.ok or not _parse_workspace_handle(m_alone):
            return ConcurrentCommitsRowResult(
                case=case,
                k=k,
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason=f"alone mount: {m_alone.error}",
            )
        ws_alone = _parse_workspace_handle(m_alone)
        assert ws_alone is not None
        tracker.add_workspace(ws_alone)
        e_alone = cli.exec_in_workspace(ws_alone, edit_cmd_fn(alone_branch), timeout_s=budget_s)
        if not e_alone.ok:
            return ConcurrentCommitsRowResult(
                case=case,
                k=k,
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason=f"alone exec: {e_alone.error}",
            )
        c_alone = cli.call(["workspace", "commit", ws_alone], timeout_s=budget_s)
        if not c_alone.ok:
            return ConcurrentCommitsRowResult(
                case=case,
                k=k,
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {c_alone.returncode}",
                reason=f"alone commit: {c_alone.error}",
            )
        alone_ms = c_alone.duration_ms
        u_alone = cli.call(["workspace", "unmount", ws_alone], timeout_s=budget_s)
        if u_alone.ok:
            tracker.remove_workspace_record(ws_alone)

        # Mount K Workspaces and apply one small edit to each before the barrier
        handles: list[str] = []
        for b in branches[:k]:
            m_res = cli.call(
                ["workspace", "mount", f"{store}/{project}", b, "--sandbox", sandbox],
                timeout_s=budget_s,
            )
            ws = _parse_workspace_handle(m_res) if m_res.ok else None
            if not m_res.ok or not ws:
                return ConcurrentCommitsRowResult(
                    case=case,
                    k=k,
                    ok=False,
                    prep_ms=prep_ms,
                    outcome="failed",
                    reason=f"mount {b}: {m_res.error}",
                )
            tracker.add_workspace(ws)
            handles.append(ws)
            e_res = cli.exec_in_workspace(ws, edit_cmd_fn(b), timeout_s=budget_s)
            if not e_res.ok:
                return ConcurrentCommitsRowResult(
                    case=case,
                    k=k,
                    ok=False,
                    prep_ms=prep_ms,
                    outcome="failed",
                    reason=f"exec {b}: {e_res.error}",
                )

        # Fire K commits simultaneously behind a barrier
        barrier = threading.Barrier(k)
        results: list[CallResult | None] = [None] * k

        def _worker(idx: int, ws_handle: str) -> None:
            barrier.wait()
            results[idx] = cli.call(["workspace", "commit", ws_handle], timeout_s=budget_s)

        threads = [threading.Thread(target=_worker, args=(i, h)) for i, h in enumerate(handles)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        commit_times: list[float] = []
        for idx, res in enumerate(results):
            if res is None or not res.ok:
                return ConcurrentCommitsRowResult(
                    case=case,
                    k=k,
                    ok=False,
                    prep_ms=prep_ms,
                    outcome=f"failed: exit {res.returncode if res else -1}",
                    reason=f"concurrent commit #{idx + 1}: {res.error if res else 'no result'}",
                )
            commit_times.append(res.duration_ms)

        # Unmount outside the concurrent commit timer
        for h in handles:
            u_res = cli.call(["workspace", "unmount", h], timeout_s=budget_s)
            if u_res.ok:
                tracker.remove_workspace_record(h)

        fastest = min(commit_times)
        slowest = max(commit_times)
        extra_wait = max(0.0, slowest - alone_ms)
        extra_ratio = (extra_wait / alone_ms) if alone_ms > 0 else 0.0

        return ConcurrentCommitsRowResult(
            case=case,
            k=k,
            ok=True,
            alone_ms=alone_ms,
            commit_times_ms=commit_times,
            fastest_ms=fastest,
            slowest_ms=slowest,
            extra_wait_ms=extra_wait,
            extra_ratio=extra_ratio,
            prep_ms=prep_ms,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup_agg.record_tracker(f"{case}/K={k}", tracker, recs)


def run_store_call(
    cli: LayerFSCLI,
    cleanup_agg: CampaignCleanup,
    *,
    suite: str,
    case: str,
    size: str,
    call_display: str,
    prepare_fn: Callable[[LayerFSCLI, ResourceTracker, str, str], tuple[PrepResult, list[str], bytes | None]],
    paged: bool = False,
    budget_s: float = 15.0,
    backend: StoreBackend | None = None,
) -> StoreCallRowResult:
    """Time one Store CLI call (no Sandbox/mount), exhausting all pages when `paged=True`."""
    store, project, _ = make_row_names(suite, case, size)
    tracker = ResourceTracker(backend=backend)
    row_label = f"{case}/{size}" if size and size != "—" else case
    prep_ms = 0.0

    try:
        prep, call_args, stdin_bytes = prepare_fn(cli, tracker, store, project)
        prep_ms = prep.duration_ms
        if not prep.ok:
            return StoreCallRowResult(
                case=case,
                call_display=call_display,
                size=size,
                ok=False,
                prep_ms=prep_ms,
                outcome="failed",
                reason=f"prep failed: {prep.error}",
            )

        if paged:
            p_res = cli.call_paged(call_args, timeout_s=budget_s)
            if not p_res.ok:
                rc = p_res.last_call.returncode if p_res.last_call else -1
                return StoreCallRowResult(
                    case=case,
                    call_display=call_display,
                    size=size,
                    ok=False,
                    prep_ms=prep_ms,
                    outcome=f"failed: exit {rc}",
                    reason=p_res.error,
                )
            return StoreCallRowResult(
                case=case,
                call_display=call_display,
                size=size,
                ok=True,
                call_ms=p_res.duration_ms,
                pages=p_res.pages,
                prep_ms=prep_ms,
            )

        res = cli.call(call_args, stdin_bytes=stdin_bytes, timeout_s=budget_s)
        if not res.ok:
            return StoreCallRowResult(
                case=case,
                call_display=call_display,
                size=size,
                ok=False,
                prep_ms=prep_ms,
                outcome=f"failed: exit {res.returncode}",
                reason=res.error,
            )
        return StoreCallRowResult(
            case=case,
            call_display=call_display,
            size=size,
            ok=True,
            call_ms=res.duration_ms,
            pages=1,
            prep_ms=prep_ms,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup_agg.record_tracker(row_label, tracker, recs)


def probe_store_stats(
    cli: LayerFSCLI,
    store: str,
    *,
    backend: StoreBackend | None = None,
    timeout_s: float = 60.0,
) -> tuple[bool, dict[str, Any], str]:
    """Read `store get <s> --with stats` and resolve Store `size` via `backend` (`pg_database_size` on PG)."""
    res = cli.call(["store", "get", store, "--with", "stats"], timeout_s=timeout_s)
    if not res.ok:
        return False, {}, f"store get --with stats: {res.error}"
    if not isinstance(res.data, dict):
        return False, {}, "store get --with stats: non-object JSON"
    stats = dict(res.data.get("stats") if isinstance(res.data.get("stats"), dict) else res.data)
    if backend is not None:
        ok_sz, sz_bytes, err_sz = backend.store_size_bytes(cli, store, stats, timeout_s=timeout_s)
        if not ok_sz:
            return False, {}, err_sz
        stats["size"] = sz_bytes
    return True, stats, ""


def probe_commits_detail(
    cli: LayerFSCLI,
    store: str,
    project: str,
    branch: str,
    *,
    timeout_s: float = 60.0,
) -> tuple[bool, list[dict[str, Any]], str]:
    """Read every page of `commit list <s>/<p> <branch> --detail`, oldest first."""
    p_res = cli.call_paged(["commit", "list", f"{store}/{project}", branch, "--detail"], timeout_s=timeout_s)
    if not p_res.ok:
        return False, [], f"commit list --detail: {p_res.error}"
    # `commit list` returns newest first; reverse for chronological order
    items = [item for item in reversed(p_res.items) if isinstance(item, dict)]
    return True, items, ""


def compute_storage_headline(
    *,
    empty_store_size_b: int,
    final_store_size_b: int,
    per_commit: list[StorageCommitEntry],
) -> tuple[float, float, float, float, float]:
    """Compute (raw_mb, stored_mb, raw_over_stored, dedup_x, compression_x) per #221.

    - Raw = sum of Commit `size`.
    - Stored = final Store `size` - empty-Store `size` (SQLite file + WAL).
    - Dedup = Raw / sum(`new_canonical_bytes`).
    - Compression = sum(`new_canonical_bytes`) / sum(`new_stored_bytes`).
    """
    raw_b = sum(c.size_b for c in per_commit)
    stored_b = max(0, final_store_size_b - empty_store_size_b)
    sum_canonical = sum(c.new_canonical_b for c in per_commit)
    sum_stored_new = sum(c.new_stored_b for c in per_commit)

    raw_mb = raw_b / 1_000_000.0
    stored_mb = stored_b / 1_000_000.0
    raw_over_stored = (raw_b / stored_b) if stored_b > 0 else 0.0
    dedup_x = (raw_b / sum_canonical) if sum_canonical > 0 else 0.0
    compression_x = (sum_canonical / sum_stored_new) if sum_stored_new > 0 else 0.0
    return raw_mb, stored_mb, raw_over_stored, dedup_x, compression_x
