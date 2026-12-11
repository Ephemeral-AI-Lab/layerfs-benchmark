"""Unit tests for the shared LayerFS 2.0 benchmark runner."""

from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from shared.src.cli import HostMetrics, LayerFSCLI, RunIdentity
from shared.src.generators import (
    SeededEditGenerator,
    WholeFileUniqueTracker,
    generate_pseudo_code_tree,
    generate_tiny_files_tree,
)
from shared.src.report import (
    grows_with_size,
    render_call_speed_report,
    render_storage_report,
    render_workspace_speed_report,
    write_report,
)
from shared.src.resources import CampaignCleanup, ResourceTracker
from shared.src.store import (
    PostgresConfig,
    PostgresStoreBackend,
    SqliteStoreBackend,
    add_store_arg,
    format_run_command,
    resolve_store_context,
    validate_pg_identifier,
)
from shared.src.runner import (
    CycleTiming,
    RepeatCyclesRowResult,
    StorageCommitEntry,
    StorageCompactInfo,
    StorageRowResult,
    StoreCallRowResult,
    WorkspaceRowResult,
    compute_storage_headline,
    run_concurrent_commits,
    run_repeat_cycles,
    run_store_call,
    run_workspace_one_shot,
)


def _make_fake_cli(tmp_dir: Path, script_body: str) -> Path:
    cli = tmp_dir / "fake-layerfs"
    cli.write_text("#!/usr/bin/env python3\n" + script_body, encoding="utf-8", newline="\n")
    cli.chmod(cli.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return cli


FAKE_CLI_SCRIPT = r"""
import json, os, sys
from pathlib import Path

log_file = os.environ.get("FAKE_LOG")
args = sys.argv[1:]
if log_file:
    with open(log_file, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(args) + "\n")
# as LayerFS main: a call without an author is refused, and the answer is text unless --json
if not os.environ.get("LAYERFS_AUTHOR"):
    sys.stderr.write("error: every call needs an author: pass --author <name> or set LAYERFS_AUTHOR  (InvalidInput)\n")
    sys.exit(125)
if "--json" not in args:
    print("done")
    sys.exit(0)
args = [a for a in args if a != "--json"]

if args[:2] == ["store", "create"]:
    print(json.dumps({"store": args[2]}))
elif args[:2] == ["store", "connect"]:
    pw = sys.stdin.read().strip()
    if os.environ.get("FAIL_CONNECT") == "1":
        sys.stderr.write("connect refused\n")
        sys.exit(1)
    if "--password-stdin" not in args or not pw:
        sys.stderr.write("missing password on stdin\n")
        sys.exit(1)
    print(json.dumps({"ok": True, "outcome": "connected", "store": args[2]}))
elif args[:2] == ["store", "attach"]:
    print(json.dumps({"ok": True, "outcome": "attached"}))
elif args[:2] == ["store", "disconnect"]:
    print(json.dumps({"ok": True}))
elif args[:2] == ["store", "get"]:
    print(json.dumps({"engine": "postgresql", "stats": {"size": 12345, "canonical_bytes": 1000, "stored_bytes": 500, "metadata_bytes": 100}}))
elif args[:2] == ["project", "init"]:
    print(json.dumps({"commit": "c0001"}))
elif args[:2] == ["branch", "fork"]:
    print(json.dumps({"branch": args[3]}))
elif args[:2] == ["store", "move"]:
    print(json.dumps({"moved": True}))
elif args[:2] == ["sandbox", "create"]:
    print(json.dumps({"sandbox": args[2]}))
elif args[:2] == ["workspace", "mount"]:
    sb = args[args.index("--sandbox") + 1]
    br = args[3]
    print(json.dumps({"workspace": f"{sb}:{br}", "path": "/mnt/ws"}))
elif args[:2] == ["workspace", "exec"]:
    cmd = args[3]
    if "FAIL_EXEC" in cmd:
        print(json.dumps({"exit_code": 7, "stdout": "", "stderr": "boom"}))
    else:
        print(json.dumps({"exit_code": 0, "stdout": "ok 123.4 files/s\n", "stderr": ""}))
elif args[:2] == ["workspace", "commit"]:
    print(json.dumps({"commit": "c0002"}))
elif args[:2] == ["workspace", "unmount"]:
    busy_flag = os.environ.get("FAKE_BUSY_ONCE")
    if busy_flag and os.path.exists(busy_flag):
        os.unlink(busy_flag)
        sys.stderr.write('{"error":"Busy","message":"cancel them with workspace.cancel"}\n')
        sys.exit(1)
    print(json.dumps({"unmounted": True}))
elif args[:2] == ["workspace", "cancel"]:
    print(json.dumps({"outcome": "cancelled"}))
elif args[:2] == ["sandbox", "remove"]:
    print(json.dumps({"removed": True}))
elif args[:2] == ["store", "remove"]:
    print(json.dumps({"removed": True}))
elif args[:2] == ["commit", "list"]:
    if "--cursor" not in args:
        print(json.dumps({"items": [{"commit": "c2"}, {"commit": "c1"}], "next_cursor": "p2"}))
    else:
        print(json.dumps({"items": [{"commit": "c0"}], "next_cursor": None}))
elif args[:2] == ["file", "stat"]:
    if os.environ.get("FAIL_STAT") == "1":
        sys.stderr.write("not found\n")
        sys.exit(1)
    print(json.dumps({"type": "file", "size": 42}))
else:
    print(json.dumps({"ok": True}))
"""


class SharedRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="lfs-shared-test-"))
        self.log_path = self.tmp / "calls.jsonl"
        self.cli_path = _make_fake_cli(self.tmp, FAKE_CLI_SCRIPT)
        self.cli = LayerFSCLI(
            self.cli_path,
            self.tmp / "root",
            author="bench-test",
            extra_env={"FAKE_LOG": str(self.log_path)},
        )
        self.identity = RunIdentity(
            layerfs_commit="a" * 40,
            cli_sha256="1" * 64,
            daemon_sha256="2" * 64,
            bundle_sha256="3" * 64,
            build_profile="release",
            image_tag="layerfs-bench:v2",
            image_id="sha256:" + "4" * 64,
            benchmark_commit="8087786",
        )

    def test_every_call_asks_for_json_and_names_its_author(self) -> None:
        res = self.cli.call(["store", "create", "s"])
        self.assertTrue(res.ok)
        self.assertEqual(res.data, {"store": "s"})
        logged = json.loads(self.log_path.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(logged[-1], "--json")

    def test_a_call_without_an_author_is_refused_once(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "LAYERFS_AUTHOR"}
        with mock.patch.dict(os.environ, env, clear=True):
            cli = LayerFSCLI(self.cli_path, self.tmp / "root", extra_env={"FAKE_LOG": str(self.log_path)})
            res = cli.call(["store", "create", "s"])
        self.assertFalse(res.ok)
        self.assertEqual(res.returncode, 125)
        self.assertIn("needs an author", res.error)
        self.assertEqual(len(self.log_path.read_text(encoding="utf-8").splitlines()), 1)

    def test_requires_absolute_cli_path(self) -> None:
        with self.assertRaises(ValueError):
            LayerFSCLI("relative/layerfs", self.tmp / "root")

    def test_paged_call_accumulates_pages_and_items(self) -> None:
        res = self.cli.call_paged(["commit", "list", "s/p", "lane"])
        self.assertTrue(res.ok)
        self.assertEqual(res.pages, 2)
        self.assertEqual(len(res.items), 3)
        self.assertGreater(res.duration_ms, 0.0)

    def test_single_attempt_no_retry_on_failure(self) -> None:
        cli_fail = LayerFSCLI(
            self.cli_path,
            self.tmp / "root",
            author="bench-test",
            extra_env={"FAKE_LOG": str(self.log_path), "FAIL_STAT": "1"},
        )
        res = cli_fail.call(["file", "stat", "s/p", "lane", "x"])
        self.assertFalse(res.ok)
        self.assertEqual(res.returncode, 1)
        calls = [json.loads(line) for line in self.log_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(calls), 1)

    def test_workspace_one_shot_and_cleanup(self) -> None:
        cleanup = CampaignCleanup()
        from shared.src.generators import PrepResult

        def prep(cli, tracker, store, project):
            tracker.add_store(store)
            return PrepResult(True, 1.0)

        row = run_workspace_one_shot(
            self.cli,
            self.identity,
            cleanup,
            suite="demo",
            case="E1",
            size="1 MiB",
            branch="lane",
            command="echo ok",
            prepare_fn=prep,
        )
        self.assertTrue(row.ok)
        self.assertIsNotNone(row.mount_ms)
        self.assertIsNotNone(row.exec_ms)
        self.assertIsNotNone(row.commit_ms)
        self.assertIsNotNone(row.unmount_ms)
        self.assertTrue(cleanup.is_complete)

    def test_nonzero_exec_exit_code_marks_row_failed(self) -> None:
        cleanup = CampaignCleanup()
        from shared.src.generators import PrepResult

        def prep(cli, tracker, store, project):
            tracker.add_store(store)
            return PrepResult(True, 1.0)

        row = run_workspace_one_shot(
            self.cli,
            self.identity,
            cleanup,
            suite="demo",
            case="E1",
            size="1 MiB",
            branch="lane",
            command="FAIL_EXEC",
            prepare_fn=prep,
        )
        self.assertFalse(row.ok)
        self.assertIsNone(row.mount_ms)
        self.assertIsNone(row.exec_ms)
        self.assertIn("7", row.outcome)
        self.assertTrue(cleanup.is_complete)

    def test_repeat_cycles_and_concurrent_commits(self) -> None:
        cleanup = CampaignCleanup()
        from shared.src.generators import PrepResult

        def prep(cli, tracker, store, project):
            tracker.add_store(store)
            return PrepResult(True, 1.0)

        w1 = run_repeat_cycles(
            self.cli,
            self.identity,
            cleanup,
            suite="repeat-cycles",
            case="W1",
            branch="lane",
            cycles=3,
            keep_open=False,
            command_for_cycle=lambda i: f"echo {i}",
            prepare_fn=prep,
        )
        self.assertTrue(w1.ok)
        self.assertEqual(len(w1.cycles), 3)

        w2 = run_repeat_cycles(
            self.cli,
            self.identity,
            cleanup,
            suite="repeat-cycles",
            case="W2",
            branch="lane",
            cycles=3,
            keep_open=True,
            command_for_cycle=lambda i: f"echo {i}",
            prepare_fn=prep,
        )
        self.assertTrue(w2.ok)
        self.assertIsNotNone(w2.cycles[0].mount_ms)
        self.assertIsNone(w2.cycles[1].mount_ms)
        self.assertIsNotNone(w2.cycles[-1].unmount_ms)

        w3 = run_concurrent_commits(
            self.cli,
            self.identity,
            cleanup,
            suite="concurrent-commits",
            case="W3",
            k=2,
            branches=["b1", "b2"],
            alone_branch="alone",
            edit_cmd_fn=lambda b: f"echo {b}",
            prepare_fn=prep,
        )
        self.assertTrue(w3.ok)
        self.assertEqual(len(w3.commit_times_ms), 2)
        self.assertTrue(cleanup.is_complete)

    def test_store_call_row(self) -> None:
        cleanup = CampaignCleanup()
        from shared.src.generators import PrepResult

        def prep(cli, tracker, store, project):
            tracker.add_store(store)
            return PrepResult(True, 1.0), ["commit", "list", f"{store}/{project}", "lane"], None

        row = run_store_call(
            self.cli,
            cleanup,
            suite="history-reads",
            case="H3",
            size="D=10",
            call_display="commit list s/p lane",
            prepare_fn=prep,
            paged=True,
        )
        self.assertTrue(row.ok)
        self.assertEqual(row.pages, 2)
        self.assertTrue(cleanup.is_complete)

    def test_growth_rule_threshold(self) -> None:
        self.assertFalse(grows_with_size([1.0, 2.5, 4.0]))  # >2x but <= 5ms delta
        self.assertFalse(grows_with_size([10.0, 15.0, 19.0]))  # >5ms delta but <= 2x
        self.assertTrue(grows_with_size([10.0, 15.0, 21.0]))  # >2x and >5ms delta

    def test_report_wall_time_and_cycle_totals(self) -> None:
        h0 = HostMetrics(0.5, 100.0, 90.0, monotonic_s=1000.0)
        h1 = HostMetrics(0.6, 99.5, 89.5, monotonic_s=1042.25)
        md = render_workspace_speed_report(
            batch="fs-workspace-lifecycle",
            suite="repeat-cycles",
            issue=220,
            date_str="2026-12-02",
            identity=self.identity,
            host_start=h0,
            host_end=h1,
            command_str="python3 run.py",
            rows=[],
            observations=["Obs"],
            limitations=["Lim"],
            cleanup=CampaignCleanup(),
            repeat_rows=[
                RepeatCyclesRowResult(
                    "W1",
                    "2 cycles",
                    True,
                    cycles=[CycleTiming(1, 5.0, 6.0, 7.0, 3.0), CycleTiming(2, 4.0, 5.0, 6.0, 2.0)],
                    mount_ms=9.0,
                    exec_ms=11.0,
                    commit_ms=13.0,
                    unmount_ms=5.0,
                )
            ],
        )
        self.assertIn("| Wall time | 42.2 s for the whole suite", md)
        self.assertIn("| W1 | 2 cycles, total | 9.0 | 11.0 | 13.0 | 5.0 |", md)
        self.assertIn("Each time above is the sum over all cycles, not one call", md)

        no_clock = render_workspace_speed_report(
            batch="fs-workspace-one-shot",
            suite="large-file-edit",
            issue=219,
            date_str="2026-12-02",
            identity=self.identity,
            host_start=HostMetrics(0.5, 100.0, 90.0),
            host_end=HostMetrics(0.6, 99.5, 89.5),
            command_str="python3 run.py",
            rows=[WorkspaceRowResult("E1", "1 MiB", True, 10.0, 5.0, 12.0, 4.0)],
            observations=["Obs"],
            limitations=["Lim"],
            cleanup=CampaignCleanup(),
        )
        self.assertIn("| Wall time | not recorded |", no_clock)

    def test_generators_and_seeded_edits(self) -> None:
        tiny_dir = self.tmp / "tiny"
        generate_tiny_files_tree(tiny_dir, 120)
        self.assertEqual((tiny_dir / "d0" / "f0").stat().st_size, 0)
        self.assertEqual((tiny_dir / "d0" / "f1").stat().st_size, 37)
        self.assertEqual((tiny_dir / "d1" / "f19").stat().st_size, (119 * 37) % 4097)

        pseudo_dir = self.tmp / "pseudo"
        state = generate_pseudo_code_tree(pseudo_dir, file_count=40, seed=1, keep_lines_in_memory=True)
        gen = SeededEditGenerator(state, seed=1)
        commits = [gen.next_commit_changes(5) for _ in range(20)]
        self.assertEqual(len(commits), 20)
        for batch in commits:
            self.assertEqual(len(batch), 5)
        hot_hits = sum(1 for b in commits if any(c.get("path", "").lstrip("/") == state.hot_file for c in b))
        self.assertEqual(hot_hits, 2)

        wfu = WholeFileUniqueTracker()
        wfu.add_bytes(b"abc")
        wfu.add_bytes(b"abc")
        wfu.add_bytes(b"defg")
        self.assertEqual(wfu.total_bytes, 7)

    def test_storage_headline_and_report_rendering(self) -> None:
        per_commit = [
            StorageCommitEntry(1, "file", 10_000_000, 10_000_000, 2_000_000, 100_000, 2_500_000),
            StorageCommitEntry(2, "file", 10_000_000, 1_000_000, 200_000, 50_000, 2_800_000),
        ]
        raw_mb, stored_mb, r_over_s, dedup_x, comp_x = compute_storage_headline(
            empty_store_size_b=100_000,
            final_store_size_b=2_800_000,
            per_commit=per_commit,
        )
        self.assertAlmostEqual(raw_mb, 20.0)
        self.assertAlmostEqual(stored_mb, 2.7)
        self.assertGreater(r_over_s, 7.0)
        self.assertAlmostEqual(dedup_x, 20_000_000 / 11_000_000)
        self.assertAlmostEqual(comp_x, 11_000_000 / 2_200_000)

        h0 = HostMetrics(0.5, 100.0, 90.0)
        h1 = HostMetrics(0.6, 99.5, 89.5)
        cleanup = CampaignCleanup()

        ws_md = render_workspace_speed_report(
            batch="fs-workspace-one-shot",
            suite="large-file-edit",
            issue=219,
            date_str="2026-12-02",
            identity=self.identity,
            host_start=h0,
            host_end=h1,
            command_str="python3 run.py",
            rows=[WorkspaceRowResult("E1", "1 MiB", True, 10.0, 5.0, 12.0, 4.0)],
            observations=["Obs 1"],
            limitations=["Lim 1"],
            cleanup=cleanup,
        )
        self.assertIn("**1 of 1 rows ran; none failed; all times are diagnostics.**", ws_md)
        self.assertIn("INELIGIBLE", ws_md)

        call_md = render_call_speed_report(
            batch="fs-store-calls",
            suite="file-reads",
            issue=222,
            date_str="2026-12-02",
            identity=self.identity,
            host_start=h0,
            host_end=h1,
            command_str="python3 run.py",
            rows=[StoreCallRowResult("FR1", "file read s/p lane f", "10k", True, 12.0, 1)],
            observations=["Obs"],
            limitations=["Lim"],
            cleanup=cleanup,
            pairs=[("FR1 / FR2", 12.0, 14.0, "window vs small")],
        )
        self.assertIn("### Pairs", call_md)

        st_md = render_storage_report(
            batch="fs-storage",
            suite="compact",
            issue=221,
            date_str="2026-12-02",
            identity=self.identity,
            host_start=h0,
            host_end=h1,
            command_str="python3 run.py",
            rows=[
                StorageRowResult(
                    "R1",
                    "file",
                    2,
                    True,
                    raw_mb,
                    stored_mb,
                    r_over_s,
                    dedup_x,
                    comp_x,
                    11_000_000,
                    per_commit=per_commit,
                    compact=StorageCompactInfo(3_000_000, 1_500_000, 2_200_000, 1_000_000, 20, 5, 1_500_000, 1_600_000, 100_000, 500_000, 0, []),
                )
            ],
            observations=["Obs"],
            limitations=["Lim"],
            cleanup=cleanup,
        )
        self.assertIn("### Compact", st_md)
        self.assertIn("COMPLETE", st_md)
        self.assertIn("1" * 64, ws_md)

    def test_cleanup_cancels_busy_workspace(self) -> None:
        busy_marker = self.tmp / "busy.flag"
        busy_marker.write_text("1", encoding="utf-8")
        cli_busy = LayerFSCLI(
            self.cli_path,
            self.tmp / "root",
            author="bench-test",
            extra_env={"FAKE_LOG": str(self.log_path), "FAKE_BUSY_ONCE": str(busy_marker)},
        )
        tr = ResourceTracker()
        tr.add_workspace("sb1:lane")
        recs = tr.cleanup(cli_busy)
        self.assertTrue(all(r.ok for r in recs))
        self.assertEqual(tr.leftovers, [])
        calls = [json.loads(line) for line in self.log_path.read_text(encoding="utf-8").splitlines()]
        self.assertIn(["workspace", "cancel", "sb1:lane", "--json"], calls)

    def test_store_arg_default_and_resolve_sqlite_ignores_pg_block(self) -> None:
        import argparse

        parser = argparse.ArgumentParser()
        add_store_arg(parser)
        ns_default = parser.parse_args([])
        self.assertEqual(ns_default.store, "sqlite")
        self.assertEqual(format_run_command("a/run.py", "e.json", "sqlite"), "python3 a/run.py --env e.json")
        self.assertEqual(
            format_run_command("a/run.py", "e.json", "postgresql"),
            "python3 a/run.py --env e.json --store postgresql",
        )

        env_path = self.tmp / "env.json"
        env_path.write_text(
            json.dumps(
                {
                    "cli_path": str(self.cli_path),
                    "layerfs_root": str(self.tmp / "root"),
                    "layerfs_commit": "a" * 40,
                    "cli_sha256": "1" * 64,
                    "daemon_sha256": "2" * 64,
                    "bundle_sha256": "3" * 64,
                    "image_id": "sha256:" + "4" * 64,
                    "benchmark_commit": "8087786",
                    "author": "bench-test",
                    "postgresql": {"container": "broken-incomplete-block"},
                }
            ),
            encoding="utf-8",
        )
        _, ident, backend = resolve_store_context(env_path, "sqlite")
        self.assertIsInstance(backend, SqliteStoreBackend)
        self.assertIsNone(backend.campaign)
        self.assertEqual(ident.store_backend, "sqlite")

    def test_postgres_backend_lifecycle_and_size(self) -> None:
        from shared.src.generators import prepare_store_on_host
        from shared.src.runner import probe_store_stats

        pw_file = self.tmp / "pg-pw"
        pw_file.write_text("s3cr3t-bench-pw\n", encoding="utf-8")
        sql_log: list[str] = []

        def fake_psql(sql: str, _timeout: float) -> tuple[bool, str, str]:
            sql_log.append(sql)
            if "pg_database_size" in sql:
                return True, "98765432", ""
            return True, "", ""

        cfg = PostgresConfig(
            container="layerfs-bench-pg",
            port=54329,
            user="layerfs_bench",
            password_file=pw_file,
            image_tag="postgres:17.11",
            image_digest="sha256:" + "9" * 64,
            server_version="17.11",
            cpus="4",
            memory="4g",
        )
        pg_backend = PostgresStoreBackend(cfg, psql_runner=fake_psql)
        cleanup = CampaignCleanup()
        init_dir = self.tmp / "init_pg"
        init_dir.mkdir()
        (init_dir / "a.txt").write_text("hello", encoding="utf-8")

        def prep(cli, tracker, store, project):
            return prepare_store_on_host(
                cli,
                tracker,
                store,
                project,
                init_dir,
                branch="lane",
                move_to_machine="docker",
                backend=pg_backend,
            )

        row = run_workspace_one_shot(
            self.cli,
            self.identity,
            cleanup,
            suite="demo",
            case="E1",
            size="1 MiB",
            branch="lane",
            command="echo ok",
            prepare_fn=prep,
            backend=pg_backend,
        )
        self.assertTrue(row.ok, row.reason)
        self.assertTrue(cleanup.is_complete, cleanup.render())

        calls = [json.loads(line) for line in self.log_path.read_text(encoding="utf-8").splitlines()]
        connect_calls = [c for c in calls if c[:2] == ["store", "connect"]]
        attach_calls = [c for c in calls if c[:2] == ["store", "attach"]]
        disconnect_calls = [c for c in calls if c[:2] == ["store", "disconnect"]]
        self.assertEqual(len(connect_calls), 1)
        self.assertIn("--password-stdin", connect_calls[0])
        self.assertNotIn("s3cr3t-bench-pw", " ".join(connect_calls[0]))
        self.assertIn("--synchronous-commit", connect_calls[0])
        self.assertEqual(len(attach_calls), 1)
        self.assertEqual(len(disconnect_calls), 1)
        self.assertTrue(any(s.startswith("CREATE DATABASE ") for s in sql_log))
        self.assertTrue(any(s.startswith("DROP DATABASE IF EXISTS ") for s in sql_log))

        ok, stats, err = probe_store_stats(self.cli, "sdemo1234", backend=pg_backend)
        self.assertTrue(ok, err)
        self.assertEqual(stats["size"], 98765432)

        with self.assertRaises(ValueError):
            validate_pg_identifier("bad; DROP TABLE x")

    def test_postgres_partial_create_drops_database_on_cleanup(self) -> None:
        pw_file = self.tmp / "pg-pw2"
        pw_file.write_text("pw\n", encoding="utf-8")
        sql_log: list[str] = []

        def fake_psql(sql: str, _timeout: float) -> tuple[bool, str, str]:
            sql_log.append(sql)
            return True, "", ""

        cfg = PostgresConfig(
            container="layerfs-bench-pg",
            port=54329,
            user="layerfs_bench",
            password_file=pw_file,
            image_tag="postgres:17.11",
            image_digest="sha256:" + "9" * 64,
            server_version="17.11",
            cpus="4",
            memory="4g",
        )
        pg_backend = PostgresStoreBackend(cfg, psql_runner=fake_psql)
        cli_fail = LayerFSCLI(
            self.cli_path,
            self.tmp / "root",
            author="bench-test",
            extra_env={"FAKE_LOG": str(self.log_path), "FAIL_CONNECT": "1"},
        )
        tracker = ResourceTracker(backend=pg_backend)
        res = pg_backend.create(cli_fail, tracker, "sfail1234")
        self.assertFalse(res.ok)
        self.assertEqual(tracker.stores, [])
        self.assertEqual(tracker.databases, ["sfail1234"])
        recs = tracker.cleanup(cli_fail)
        self.assertTrue(all(r.ok for r in recs))
        self.assertEqual(tracker.leftovers, [])
        self.assertIn("DROP DATABASE IF EXISTS sfail1234 WITH (FORCE);", sql_log)

    def test_postgres_reports_and_campaign_path(self) -> None:
        from dataclasses import replace

        pg_ident = replace(
            self.identity,
            store_backend="postgresql",
            campaign="postgresql",
            store_spec="PostgreSQL 17.11 (`postgres:17.11`, `sha256:999`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`)",
        )
        h0 = HostMetrics(0.2, 100.0, 90.0)
        h1 = HostMetrics(0.3, 99.9, 89.9)
        cleanup = CampaignCleanup()

        ws_md = render_workspace_speed_report(
            batch="fs-workspace-one-shot",
            suite="large-file-edit",
            issue=219,
            date_str="2026-12-03",
            identity=pg_ident,
            host_start=h0,
            host_end=h1,
            command_str="python3 run.py --env env.json --store postgresql",
            rows=[WorkspaceRowResult("E1", "1 MiB", True, 10.0, 5.0, 12.0, 4.0)],
            observations=["Obs"],
            limitations=["Lim"],
            cleanup=cleanup,
        )
        self.assertIn("synchronous_commit=local", ws_md)
        self.assertIn("PostgreSQL 17.11", ws_md)

        call_md = render_call_speed_report(
            batch="fs-store-calls",
            suite="history-reads",
            issue=222,
            date_str="2026-12-03",
            identity=pg_ident,
            host_start=h0,
            host_end=h1,
            command_str="python3 run.py --env env.json --store postgresql",
            rows=[StoreCallRowResult("H3", "commit list s/p lane", "D=10", True, 5.0, 1)],
            observations=["Obs"],
            limitations=["Lim"],
            cleanup=cleanup,
        )
        self.assertIn("different routes", call_md)

        st_md = render_storage_report(
            batch="fs-storage",
            suite="compact",
            issue=221,
            date_str="2026-12-03",
            identity=pg_ident,
            host_start=h0,
            host_end=h1,
            command_str="python3 run.py --env env.json --store postgresql",
            rows=[
                StorageRowResult(
                    "R1",
                    "file",
                    1,
                    True,
                    10.0,
                    5.0,
                    2.0,
                    1.0,
                    2.0,
                    10_000_000,
                    compact=StorageCompactInfo(5_000_000, 3_000_000, 4_000_000, 2_000_000, 20, 5, 2_000_000, 2_000_000, None, 500_000, 0, []),
                )
            ],
            observations=["Obs"],
            limitations=["Lim"],
            cleanup=cleanup,
        )
        self.assertIn("pg_database_size", st_md)
        self.assertIn("direction only", st_md)
        self.assertIn("`reusable_bytes` null", st_md)

        dest_pg = write_report(self.tmp, "2026-12-03", "compact", "a" * 40, st_md, campaign="postgresql")
        self.assertEqual(dest_pg, self.tmp / "result" / "2026-12-03" / "compact" / ("a" * 40) / "postgresql" / "report.md")
        dest_sq = write_report(self.tmp, "2026-12-03", "compact", "a" * 40, st_md)
        self.assertEqual(dest_sq, self.tmp / "result" / "2026-12-03" / "compact" / ("a" * 40) / "report.md")

    def test_postgres_rtt_arg_and_proxy_option(self) -> None:
        import argparse
        from shared.src.store import add_store_arg, format_run_command, resolve_store_context

        parser = argparse.ArgumentParser()
        add_store_arg(parser)
        parsed = parser.parse_args(["--store", "postgresql", "--pg-rtt-ms", "10"])
        self.assertEqual(parsed.store, "postgresql")
        self.assertEqual(parsed.pg_rtt_ms, 10.0)
        self.assertEqual(
            format_run_command("fs-store-calls/history/src/run.py", "env.json", "postgresql", pg_rtt_ms=10.0),
            "python3 fs-store-calls/history/src/run.py --env env.json --store postgresql --pg-rtt-ms 10",
        )
        pw_file = self.tmp / "pg-pw-rtt"
        pw_file.write_text("pw\n", encoding="utf-8")
        env_path = self.tmp / "env_rtt.json"
        env_path.write_text(
            json.dumps(
                {
                    "cli_path": str(self.cli.cli_path),
                    "layerfs_root": str(self.cli.layerfs_root),
                    "layerfs_commit": "a" * 40,
                    "cli_sha256": "1" * 64,
                    "daemon_sha256": "2" * 64,
                    "bundle_sha256": "4" * 64,
                    "build_profile": "release",
                    "image_tag": "layerfs-bench:v2",
                    "image_id": "sha256:" + "3" * 64,
                    "benchmark_commit": "abcdef1",
                    "machine": "docker",
                    "machine_spec": "test machine",
                    "store_spec": "SQLite",
                    "host_arch": "x86_64",
                    "postgresql": {
                        "container": "layerfs-bench-pg",
                        "port": 54329,
                        "user": "layerfs_bench",
                        "password_file": str(pw_file),
                        "image_tag": "postgres:17.12",
                        "image_digest": "sha256:" + "9" * 64,
                        "server_version": "17.12",
                        "cpus": "4",
                        "memory": "4g",
                    },
                }
            ),
            encoding="utf-8",
        )
        _, ident, backend = resolve_store_context(
            env_path, "postgresql", psql_runner=lambda _s, _t: (True, "", ""), pg_rtt_ms=2.0
        )
        self.assertEqual(ident.campaign, "postgresql-rtt-2ms")
        self.assertIn("+2 ms simulated RTT", ident.store_spec)
        self.assertEqual(backend.campaign, "postgresql-rtt-2ms")


if __name__ == "__main__":
    unittest.main()
