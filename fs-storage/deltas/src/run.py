#!/usr/bin/env python3
"""Runner entry point for `fs-storage/deltas` (#221)."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import random
import sqlite3
import sys
import tempfile

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from shared.src.cli import LayerFSCLI, capture_host_metrics
from shared.src.generators import (
    ALT_IV_HEX,
    ALT_KEY_HEX,
    BIG_IV_HEX,
    BIG_KEY_HEX,
    PATCH_IV_HEX,
    PATCH_KEY_HEX,
    WholeFileUniqueTracker,
    generate_openssl_random_file,
)
from shared.src.report import fmt_mb, fmt_ratio, render_storage_report, save_local_evidence, write_report
from shared.src.resources import CampaignCleanup, ResourceTracker, make_row_names
from shared.src.runner import (
    StorageCommitEntry,
    StorageRowResult,
    compute_storage_headline,
    probe_commits_detail,
    probe_store_stats,
)
from shared.src.store import StoreBackend, add_store_arg, format_run_command, resolve_store_context


def _generate_text_corpus(seed: int = 1) -> list[list[str]]:
    """100 text files of 16-64 KiB each, deterministic (seed 1)."""
    rng = random.Random(seed)
    files_lines: list[list[str]] = []
    for f_idx in range(100):
        target = rng.randint(16 * 1024, 64 * 1024)
        lines: list[str] = []
        total = 0
        ln = 0
        while total < target:
            line = f"file_{f_idx:03d}_line_{ln:05d} = value_{(f_idx * 97 + ln * 13) % 100000:05d} # deterministic corpus text"
            lines.append(line)
            total += len(line) + 1
            ln += 1
        files_lines.append(lines)
    return files_lines


def _mutate_1pct_versions(initial_files: list[list[str]], steps: int = 20, seed: int = 1) -> list[list[str]]:
    """Return list of 20 mutated file contents (each step mutating 1% of lines in all 100 files)."""
    rng = random.Random(seed + 100)
    cur = [list(lines) for lines in initial_files]
    versions: list[list[str]] = []
    for step in range(1, steps + 1):
        step_texts: list[str] = []
        for f_idx, lines in enumerate(cur):
            n_change = max(1, len(lines) // 100)
            chosen = rng.sample(range(len(lines)), n_change)
            for idx in chosen:
                lines[idx] = f"{lines[idx].split(' @v')[0]} @v{step}"
            step_texts.append("\n".join(lines) + "\n")
        versions.append(step_texts)
    return versions


def _run_text_delta_case(
    cli: LayerFSCLI,
    identity,
    cleanup: CampaignCleanup,
    case_id: str,
    mode: str,  # "overwrite" | "temp_mv" | "new_rm"
    route: str,  # "file" | "workspace"
    initial_files: list[list[str]],
    versions: list[list[str]],
    backend: StoreBackend,
    *,
    record_cleanup: bool = True,
) -> StorageRowResult:
    store, project, sandbox = make_row_names("deltas", f"{case_id}{route[:2]}")
    tracker = ResourceTracker(backend=backend)
    wfu = WholeFileUniqueTracker()
    try:
        with tempfile.TemporaryDirectory(prefix=f"lfs-{case_id}-") as tmp_dir:
            tmp_path = Path(tmp_dir)
            init_dir = tmp_path / "init"
            init_dir.mkdir()
            cur_names = [f"f{i:03d}.txt" for i in range(100)]
            for i, lines in enumerate(initial_files):
                txt = "\n".join(lines) + "\n"
                (init_dir / cur_names[i]).write_text(txt, encoding="utf-8")
                wfu.add_text(txt)

            res = backend.create(cli, tracker, store, timeout_s=60.0)
            if not res.ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"store create: {res.error}")
            ok, empty_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=err)
            empty_size = int(empty_st.get("size", 0))

            res = cli.call(["project", "init", f"{store}/{project}", str(init_dir)], timeout_s=120.0)
            if not res.ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"project init: {res.error}")
            ok, st_init, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=err)
            sizes_after: list[int] = [int(st_init.get("size", 0))]

            res = cli.call(["branch", "fork", f"{store}/{project}", "lane", "main"], timeout_s=60.0)
            if not res.ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"branch fork: {res.error}")

            if route == "file":
                for step_idx, step_texts in enumerate(versions, 1):
                    changes = []
                    next_names = list(cur_names)
                    for i, txt in enumerate(step_texts):
                        wfu.add_text(txt)
                        old_p = cur_names[i]
                        if mode == "overwrite":
                            changes.append({"op": "write", "path": f"/{old_p}", "content": txt})
                        elif mode == "temp_mv":
                            tmp_p = f"tmp_{i:03d}_{step_idx}.txt"
                            changes.append({"op": "write", "path": f"/{tmp_p}", "content": txt})
                            changes.append({"op": "mv", "from": f"/{tmp_p}", "to": f"/{old_p}"})
                        else:  # new_rm
                            new_p = f"f{i:03d}_v{step_idx}.txt"
                            changes.append({"op": "write", "path": f"/{new_p}", "content": txt})
                            changes.append({"op": "rm", "path": f"/{old_p}"})
                            next_names[i] = new_p
                    cur_names = next_names
                    cf = tmp_path / f"changes_{step_idx}.json"
                    cf.write_text(json.dumps(changes), encoding="utf-8")
                    res = cli.call(["file", "apply", f"{store}/{project}", "lane", "--from", str(cf)], timeout_s=120.0)
                    if not res.ok:
                        return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"apply #{step_idx}: {res.error}")
                    ok, st, err = probe_store_stats(cli, store, backend=backend)
                    if not ok:
                        return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=err)
                    sizes_after.append(int(st.get("size", 0)))
            else:
                res = backend.place_on_machine(cli, store, identity.machine, timeout_s=120.0)
                if not res.ok:
                    return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"place store: {res.error}")
                res = cli.call(
                    ["sandbox", "create", sandbox, "--machine", identity.machine, "--image", identity.image_tag],
                    timeout_s=60.0,
                )
                if not res.ok:
                    return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"sandbox create: {res.error}")
                tracker.add_sandbox(sandbox)
                m_res = cli.call(["workspace", "mount", f"{store}/{project}", "lane", "--sandbox", sandbox], timeout_s=60.0)
                if not m_res.ok or not isinstance(m_res.data, dict) or not m_res.data.get("workspace"):
                    return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"mount: {m_res.error}")
                ws = str(m_res.data["workspace"])
                tracker.add_workspace(ws)
                # Mutate deterministically inside Workspace matching exact same seed & 1% rule
                for step_idx, step_texts in enumerate(versions, 1):
                    for txt in step_texts:
                        wfu.add_text(txt)
                    py = (
                        "import os, random\n"
                        f"step = {step_idx}; mode = {mode!r}\n"
                        "rng = random.Random(101)\n"
                        "for s in range(1, step + 1):\n"
                        "  for i in range(100):\n"
                        "    old = f'f{i:03d}.txt' if (mode != 'new_rm' or s == 1) else f'f{i:03d}_v{s-1}.txt'\n"
                        "    if s < step:\n"
                        "      with open(old, 'r', encoding='utf-8') as fh: lines = fh.read().splitlines()\n"
                        "      rng.sample(range(len(lines)), max(1, len(lines)//100))\n"
                        "      continue\n"
                        "    with open(old, 'r', encoding='utf-8') as fh: lines = fh.read().splitlines()\n"
                        "    chosen = rng.sample(range(len(lines)), max(1, len(lines)//100))\n"
                        "    for idx in chosen: lines[idx] = lines[idx].split(' @v')[0] + f' @v{s}'\n"
                        "    body = '\\n'.join(lines) + '\\n'\n"
                        "    if mode == 'overwrite':\n"
                        "      with open(old, 'w', encoding='utf-8') as fh: fh.write(body)\n"
                        "    elif mode == 'temp_mv':\n"
                        "      tmp = f'.tmp_{i:03d}_{s}.txt'\n"
                        "      with open(tmp, 'w', encoding='utf-8') as fh: fh.write(body)\n"
                        "      os.replace(tmp, old)\n"
                        "    else:\n"
                        "      newp = f'f{i:03d}_v{s}.txt'\n"
                        "      with open(newp, 'w', encoding='utf-8') as fh: fh.write(body)\n"
                        "      os.unlink(old)\n"
                    )
                    import shlex
                    e_res = cli.exec_in_workspace(ws, f"python3 -c {shlex.quote(py)}", timeout_s=60.0)
                    if not e_res.ok:
                        return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"exec #{step_idx}: {e_res.error}")
                    c_res = cli.call(["workspace", "commit", ws], timeout_s=60.0)
                    if not c_res.ok:
                        return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=f"commit #{step_idx}: {c_res.error}")
                    ok, st, err = probe_store_stats(cli, store, backend=backend)
                    if not ok:
                        return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=err)
                    sizes_after.append(int(st.get("size", 0)))
                u_res = cli.call(["workspace", "unmount", ws], timeout_s=60.0)
                if u_res.ok:
                    tracker.remove_workspace_record(ws)

            ok, final_st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=err)
            final_size = int(final_st.get("size", 0))
            ok, main_commits, err = probe_commits_detail(cli, store, project, "main")
            if not ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=err)
            ok, lane_commits, err = probe_commits_detail(cli, store, project, "lane")
            if not ok:
                return StorageRowResult(case_id, route, 21, False, outcome="failed", reason=err)
            commits = [*(main_commits[-1:] if main_commits else []), *lane_commits]

            init_can = int(st_init.get("canonical_bytes") or 0)
            init_st = int(st_init.get("stored_bytes") or 0)
            init_meta = int(st_init.get("metadata_bytes") or 0)
            per_commit: list[StorageCommitEntry] = []
            for idx, cm in enumerate(commits):
                is_init = str(cm.get("via") or "") == "init"
                per_commit.append(
                    StorageCommitEntry(
                        index=idx + 1,
                        via=str(cm.get("via") or route),
                        size_b=int(cm.get("size") or 0),
                        new_canonical_b=int(cm["new_canonical_bytes"]) if cm.get("new_canonical_bytes") is not None else (init_can if is_init else 0),
                        new_stored_b=int(cm["new_stored_bytes"]) if cm.get("new_stored_bytes") is not None else (init_st if is_init else 0),
                        new_metadata_b=int(cm["new_metadata_bytes"]) if cm.get("new_metadata_bytes") is not None else (init_meta if is_init else 0),
                        store_size_after_b=sizes_after[idx] if idx < len(sizes_after) else final_size,
                    )
                )
            raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
                empty_store_size_b=empty_size,
                final_store_size_b=final_size,
                per_commit=per_commit,
            )
            return StorageRowResult(
                case=case_id,
                route=route,
                commits=len(per_commit),
                ok=True,
                raw_mb=raw_mb,
                stored_mb=stored_mb,
                raw_over_stored=r_over_s,
                dedup_x=dedup_x,
                compression_x=comp_x,
                whole_file_unique_b=wfu.total_bytes,
                per_commit=per_commit,
            )
    finally:
        recs = tracker.cleanup(cli)
        if record_cleanup:
            cleanup.record_tracker(case_id, tracker, recs)


def _run_m06(
    cli: LayerFSCLI,
    identity,
    cleanup: CampaignCleanup,
    cache_root: Path,
    backend: StoreBackend,
) -> StorageRowResult:
    """M06: 64 MiB random file + 5 in-place edits in Workspace (6 Commits)."""
    store, project, sandbox = make_row_names("deltas", "M06")
    tracker = ResourceTracker(backend=backend)
    try:
        src_dir = cache_root / "m06-64m-big-only"
        big = src_dir / "big"
        if not (big.is_file() and big.stat().st_size == 64 * 1024 * 1024):
            src_dir.mkdir(parents=True, exist_ok=True)
            generate_openssl_random_file(big, 64 * 1024 * 1024, key_hex=BIG_KEY_HEX, iv_hex=BIG_IV_HEX)

        res = backend.create(cli, tracker, store, timeout_s=60.0)
        if not res.ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=res.error)
        ok, empty_st, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=err)
        empty_size = int(empty_st.get("size", 0))

        res = cli.call(["project", "init", f"{store}/{project}", str(src_dir)], timeout_s=180.0)
        if not res.ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=f"init: {res.error}")
        ok, st0, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=err)
        sizes_after = [int(st0.get("size", 0))]

        if not cli.call(["branch", "fork", f"{store}/{project}", "lane", "main"], timeout_s=60.0).ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason="branch fork failed")
        if not backend.place_on_machine(cli, store, identity.machine, timeout_s=180.0).ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason="place store failed")
        if not cli.call(["sandbox", "create", sandbox, "--machine", identity.machine, "--image", identity.image_tag], timeout_s=60.0).ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason="sandbox create failed")
        tracker.add_sandbox(sandbox)

        m_res = cli.call(["workspace", "mount", f"{store}/{project}", "lane", "--sandbox", sandbox], timeout_s=60.0)
        if not m_res.ok or not isinstance(m_res.data, dict) or not m_res.data.get("workspace"):
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=f"mount: {m_res.error}")
        ws = str(m_res.data["workspace"])
        tracker.add_workspace(ws)

        # 5 edits matching #221: insert 1B start, insert 1B mid, overwrite 4KiB mid, append 1MiB, delete first byte.
        # Generate patch4k and append1m in /tmp (outside Workspace) so neither is pre-stored in Commit #1.
        cmds = [
            "python3 -c \"d=open('big','rb').read(); open('big','wb').write(b'A'+d)\"",
            "python3 -c \"d=open('big','rb').read(); m=len(d)//2; open('big','wb').write(d[:m]+b'B'+d[m:])\"",
            (
                f"dd if=/dev/zero bs=4096 count=1 status=none "
                f"| openssl enc -aes-128-ctr -K {PATCH_KEY_HEX} -iv {PATCH_IV_HEX} -nosalt -out /tmp/patch4k "
                f"&& dd if=/tmp/patch4k of=big bs=4096 seek=8192 count=1 conv=notrunc status=none "
                f"&& rm -f /tmp/patch4k"
            ),
            (
                f"dd if=/dev/zero bs=1048576 count=1 status=none "
                f"| openssl enc -aes-128-ctr -K {ALT_KEY_HEX} -iv {ALT_IV_HEX} -nosalt -out /tmp/append1m "
                f"&& cat /tmp/append1m >> big "
                f"&& rm -f /tmp/append1m"
            ),
            "python3 -c \"d=open('big','rb').read(); open('big','wb').write(d[1:])\"",
        ]
        for idx, cmd in enumerate(cmds, 1):
            e_res = cli.exec_in_workspace(ws, cmd, timeout_s=120.0)
            if not e_res.ok:
                return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=f"edit #{idx}: {e_res.error}")
            c_res = cli.call(["workspace", "commit", ws], timeout_s=120.0)
            if not c_res.ok:
                return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=f"commit #{idx}: {c_res.error}")
            ok, st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=err)
            sizes_after.append(int(st.get("size", 0)))

        u_res = cli.call(["workspace", "unmount", ws], timeout_s=60.0)
        if u_res.ok:
            tracker.remove_workspace_record(ws)

        ok, final_st, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=err)
        final_size = int(final_st.get("size", 0))
        ok, main_commits, err = probe_commits_detail(cli, store, project, "main")
        if not ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=err)
        ok, lane_commits, err = probe_commits_detail(cli, store, project, "lane")
        if not ok:
            return StorageRowResult("M06", "workspace", 6, False, outcome="failed", reason=err)
        commits = [*(main_commits[-1:] if main_commits else []), *lane_commits]

        st0_can = int(st0.get("canonical_bytes") or 0)
        st0_st = int(st0.get("stored_bytes") or 0)
        st0_meta = int(st0.get("metadata_bytes") or 0)
        per_commit = [
            StorageCommitEntry(
                index=idx + 1,
                via=str(cm.get("via") or "workspace"),
                size_b=int(cm.get("size") or 0),
                new_canonical_b=int(cm["new_canonical_bytes"]) if cm.get("new_canonical_bytes") is not None else (st0_can if str(cm.get("via") or "") == "init" else 0),
                new_stored_b=int(cm["new_stored_bytes"]) if cm.get("new_stored_bytes") is not None else (st0_st if str(cm.get("via") or "") == "init" else 0),
                new_metadata_b=int(cm["new_metadata_bytes"]) if cm.get("new_metadata_bytes") is not None else (st0_meta if str(cm.get("via") or "") == "init" else 0),
                store_size_after_b=sizes_after[idx] if idx < len(sizes_after) else final_size,
            )
            for idx, cm in enumerate(commits)
        ]
        raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
            empty_store_size_b=empty_size,
            final_store_size_b=final_size,
            per_commit=per_commit,
        )
        # Whole-file copy-up: 6 distinct versions of `big` (4 x 64 MiB + 2 x 65 MiB)
        wfu_b = (64 * 1024 * 1024) * 4 + (65 * 1024 * 1024) * 2
        return StorageRowResult(
            case="M06",
            route="workspace",
            commits=len(per_commit),
            ok=True,
            raw_mb=raw_mb,
            stored_mb=stored_mb,
            raw_over_stored=r_over_s,
            dedup_x=dedup_x,
            compression_x=comp_x,
            whole_file_unique_b=wfu_b,
            per_commit=per_commit,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker("M06", tracker, recs)


def _ensure_m08_sqlite(cache_root: Path) -> tuple[Path, int]:
    """Create a deterministic 33,542,144 B SQLite DB (8,189 pages * 4,096 B) per #221."""
    dest = cache_root / "m08-sqlite-33542144"
    db_path = dest / "app.db"
    target_size = 33_542_144
    if not (db_path.is_file() and db_path.stat().st_size == target_size):
        dest.mkdir(parents=True, exist_ok=True)
        if db_path.exists():
            db_path.unlink()
        conn = sqlite3.connect(str(db_path))
        conn.execute("PRAGMA page_size = 4096")
        conn.execute("PRAGMA journal_mode = DELETE")
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, grp INTEGER, payload TEXT)")
        rng = random.Random(1)
        alpha = "abcdefghijklmnopqrstuvwxyz0123456789"
        # Bulk insert 106,000 rows first (~33.4 MB), then step to exact 33,542,144 B (8,189 pages)
        next_id = 1
        rows = [(i, i % 100, "".join(rng.choices(alpha, k=300))) for i in range(1, 106_001)]
        conn.executemany("INSERT INTO items VALUES (?, ?, ?)", rows)
        conn.commit()
        next_id = 106_001
        while db_path.stat().st_size < target_size:
            gap_pages = max(1, (target_size - db_path.stat().st_size) // 4096)
            batch_n = max(1, gap_pages * 10)
            batch = [(next_id + j, (next_id + j) % 100, "".join(rng.choices(alpha, k=300))) for j in range(batch_n)]
            conn.executemany("INSERT INTO items VALUES (?, ?, ?)", batch)
            conn.commit()
            next_id += batch_n
        conn.close()
    return dest, db_path.stat().st_size


def _run_m08(
    cli: LayerFSCLI,
    identity,
    cleanup: CampaignCleanup,
    cache_root: Path,
    backend: StoreBackend,
) -> StorageRowResult:
    """M08: ~33.5 MB SQLite DB, 10 Commits updating 1% of rows, then VACUUM (12 Commits)."""
    store, project, sandbox = make_row_names("deltas", "M08")
    tracker = ResourceTracker(backend=backend)
    try:
        src_dir, db_size = _ensure_m08_sqlite(cache_root)
        res = backend.create(cli, tracker, store, timeout_s=60.0)
        if not res.ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=res.error)
        ok, empty_st, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=err)
        empty_size = int(empty_st.get("size", 0))

        res = cli.call(["project", "init", f"{store}/{project}", str(src_dir)], timeout_s=120.0)
        if not res.ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=f"init: {res.error}")
        ok, st0, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=err)
        sizes_after = [int(st0.get("size", 0))]

        if not cli.call(["branch", "fork", f"{store}/{project}", "lane", "main"], timeout_s=60.0).ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason="branch fork failed")
        if not backend.place_on_machine(cli, store, identity.machine, timeout_s=120.0).ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason="place store failed")
        if not cli.call(["sandbox", "create", sandbox, "--machine", identity.machine, "--image", identity.image_tag], timeout_s=60.0).ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason="sandbox create failed")
        tracker.add_sandbox(sandbox)

        m_res = cli.call(["workspace", "mount", f"{store}/{project}", "lane", "--sandbox", sandbox], timeout_s=60.0)
        if not m_res.ok or not isinstance(m_res.data, dict) or not m_res.data.get("workspace"):
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=f"mount: {m_res.error}")
        ws = str(m_res.data["workspace"])
        tracker.add_workspace(ws)

        # 10 Commits updating 1% of rows (grp = step % 100), then VACUUM
        for step in range(1, 11):
            sql = f"UPDATE items SET payload = substr(payload, 1, 290) || printf('u%09d', id + {step}) WHERE grp = {step};"
            e_res = cli.exec_in_workspace(ws, f"sqlite3 app.db \"{sql}\"", timeout_s=120.0)
            if not e_res.ok:
                return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=f"update #{step}: {e_res.error}")
            c_res = cli.call(["workspace", "commit", ws], timeout_s=120.0)
            if not c_res.ok:
                return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=f"commit #{step}: {c_res.error}")
            ok, st, err = probe_store_stats(cli, store, backend=backend)
            if not ok:
                return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=err)
            sizes_after.append(int(st.get("size", 0)))

        # Commit 12: VACUUM
        e_res = cli.exec_in_workspace(ws, "sqlite3 app.db 'VACUUM;'", timeout_s=180.0)
        if not e_res.ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=f"vacuum: {e_res.error}")
        c_res = cli.call(["workspace", "commit", ws], timeout_s=120.0)
        if not c_res.ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=f"vacuum commit: {c_res.error}")
        ok, st, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=err)
        sizes_after.append(int(st.get("size", 0)))

        u_res = cli.call(["workspace", "unmount", ws], timeout_s=60.0)
        if u_res.ok:
            tracker.remove_workspace_record(ws)

        ok, final_st, err = probe_store_stats(cli, store, backend=backend)
        if not ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=err)
        final_size = int(final_st.get("size", 0))
        ok, main_commits, err = probe_commits_detail(cli, store, project, "main")
        if not ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=err)
        ok, lane_commits, err = probe_commits_detail(cli, store, project, "lane")
        if not ok:
            return StorageRowResult("M08", "workspace", 12, False, outcome="failed", reason=err)
        commits = [*(main_commits[-1:] if main_commits else []), *lane_commits]

        st0_can = int(st0.get("canonical_bytes") or 0)
        st0_st = int(st0.get("stored_bytes") or 0)
        st0_meta = int(st0.get("metadata_bytes") or 0)
        per_commit = [
            StorageCommitEntry(
                index=idx + 1,
                via=str(cm.get("via") or "workspace"),
                size_b=int(cm.get("size") or 0),
                new_canonical_b=int(cm["new_canonical_bytes"]) if cm.get("new_canonical_bytes") is not None else (st0_can if str(cm.get("via") or "") == "init" else 0),
                new_stored_b=int(cm["new_stored_bytes"]) if cm.get("new_stored_bytes") is not None else (st0_st if str(cm.get("via") or "") == "init" else 0),
                new_metadata_b=int(cm["new_metadata_bytes"]) if cm.get("new_metadata_bytes") is not None else (st0_meta if str(cm.get("via") or "") == "init" else 0),
                store_size_after_b=sizes_after[idx] if idx < len(sizes_after) else final_size,
            )
            for idx, cm in enumerate(commits)
        ]
        raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
            empty_store_size_b=empty_size,
            final_store_size_b=final_size,
            per_commit=per_commit,
        )
        return StorageRowResult(
            case="M08",
            route="workspace",
            commits=len(per_commit),
            ok=True,
            raw_mb=raw_mb,
            stored_mb=stored_mb,
            raw_over_stored=r_over_s,
            dedup_x=dedup_x,
            compression_x=comp_x,
            whole_file_unique_b=db_size * len(per_commit),
            per_commit=per_commit,
        )
    finally:
        recs = tracker.cleanup(cli)
        cleanup.record_tracker("M08", tracker, recs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run fs-storage/deltas")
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

    initial_files = _generate_text_corpus(seed=1)
    versions = _mutate_1pct_versions(initial_files, steps=20, seed=1)

    # Pre-check (#221): M03 file route vs workspace route
    print("[deltas] running one-time M03 file-vs-workspace route pre-check...", flush=True)
    pre_file = _run_text_delta_case(cli, identity, cleanup, "M03-pre-file", "overwrite", "file", initial_files, versions, backend, record_cleanup=True)
    pre_ws = _run_text_delta_case(cli, identity, cleanup, "M03-pre-ws", "overwrite", "workspace", initial_files, versions, backend, record_cleanup=True)
    file_new_stored = sum(c.new_stored_b for c in pre_file.per_commit) if pre_file.ok else -1
    ws_new_stored = sum(c.new_stored_b for c in pre_ws.per_commit) if pre_ws.ok else -1
    diff_pct = (
        abs(file_new_stored - ws_new_stored) / max(1, ws_new_stored) * 100.0
        if (file_new_stored > 0 and ws_new_stored > 0)
        else 0.0
    )
    text_route = "workspace" if diff_pct > 1.0 else "file"
    precheck_note = (
        f"M03 route pre-check: file Σ new_stored_bytes = {file_new_stored:,} B vs workspace = {ws_new_stored:,} B "
        f"(diff {diff_pct:.2f}%); selected `{text_route}` route for M03, M04, M05."
    )
    print(f"[deltas] {precheck_note}", flush=True)

    rows: list[StorageRowResult] = []
    # Note: LayerFS 2.0 `file.apply` `mv` returns Exists when destination exists, so M04
    # (write temp + mv over existing file) runs on the `workspace` route (POSIX atomic rename).
    m04_note = "M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination."
    for cid, mode in (("M03", "overwrite"), ("M04", "temp_mv"), ("M05", "new_rm")):
        case_route = "workspace" if cid == "M04" else text_route
        print(f"[deltas] running {cid} via {case_route}...", flush=True)
        r = _run_text_delta_case(cli, identity, cleanup, cid, mode, case_route, initial_files, versions, backend)
        rows.append(r)
        print(f"[deltas] {cid}: ok={r.ok} raw={fmt_mb(r.raw_mb)}MB stored={fmt_mb(r.stored_mb)}MB", flush=True)

    print("[deltas] running M06...", flush=True)
    rows.append(_run_m06(cli, identity, cleanup, cache_root, backend))
    print(f"[deltas] M06: ok={rows[-1].ok} raw={fmt_mb(rows[-1].raw_mb)}MB stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    print("[deltas] running M08...", flush=True)
    rows.append(_run_m08(cli, identity, cleanup, cache_root, backend))
    print(f"[deltas] M08: ok={rows[-1].ok} raw={fmt_mb(rows[-1].raw_mb)}MB stored={fmt_mb(rows[-1].stored_mb)}MB", flush=True)

    host_end = capture_host_metrics()
    by_case = {r.case: r for r in rows if r.ok}
    obs = [precheck_note, m04_note]
    for cid in ("M03", "M04", "M05"):
        if cid in by_case:
            r = by_case[cid]
            obs.append(f"{cid} ({r.route}): Raw {fmt_mb(r.raw_mb)} MB → Stored {fmt_mb(r.stored_mb)} MB ({fmt_ratio(r.raw_over_stored)}).")
    if "M06" in by_case:
        r = by_case["M06"]
        edits_new = [c.new_stored_b for c in r.per_commit[1:]]
        obs.append(f"M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = {edits_new} B; total Stored {fmt_mb(r.stored_mb)} MB ({fmt_ratio(r.raw_over_stored)}).")
    if "M08" in by_case:
        r = by_case["M08"]
        upd_avg = sum(c.new_stored_b for c in r.per_commit[1:11]) / max(1, len(r.per_commit[1:11]))
        vac_b = r.per_commit[-1].new_stored_b if len(r.per_commit) >= 12 else 0
        obs.append(f"M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = {upd_avg:,.0f} B; `VACUUM` Commit = {vac_b:,} B.")

    limitations = [
        f"Machine: {identity.machine_spec}; nothing timed; Store `dedupe` field unused.",
        precheck_note,
        m04_note,
    ]
    md = render_storage_report(
        batch="fs-storage",
        suite="deltas",
        issue=221,
        date_str=args.date,
        identity=identity,
        host_start=host_start,
        host_end=host_end,
        command_str=format_run_command("fs-storage/deltas/src/run.py", args.env, args.store),
        rows=rows,
        observations=obs,
        limitations=limitations,
        cleanup=cleanup,
    )
    report_path = write_report(REPO_ROOT, args.date, "deltas", identity.layerfs_commit, md, campaign=backend.campaign)
    save_local_evidence(REPO_ROOT, args.date, "deltas", identity.layerfs_commit, {"precheck": precheck_note, "rows": rows}, campaign=backend.campaign)
    print(f"[deltas] report written to {report_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
