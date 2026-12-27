"""Exercise the local probes on tiny independent fixtures, never on a campaign row."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import ntfs_walk as ntfs
import walk_diagnostic as probe
from native_host import Blocked, Host
from run_windows import build_cases, generate_tiny_files_tree


class Trace(unittest.TestCase):
    def test_official_timeout_reports_only_observed_progress(self):
        host = Host.__new__(Host)
        host.bin = Path("bash")
        for partial, expected in [
            (b"42\t.\nprivate", "du size line received"),
            (b"42\t.", "no complete du size line received"),
            (None, "no complete du size line received"),
        ]:
            host.capture = Mock(side_effect=subprocess.TimeoutExpired("bash", 1, output=partial))
            with self.assertRaises(TimeoutError) as failed:
                host.execute(probe.COMMAND, Path("input"), {}, time.perf_counter_ns() + 10**9)
            self.assertEqual(str(failed.exception), f"child exceeded remaining wall budget ({expected})")
            host.capture.assert_called_once()
            self.assertEqual(host.capture.call_args.args[0][-1], probe.COMMAND)
        host.capture = Mock(side_effect=subprocess.TimeoutExpired("bash", 1, output=b"42\t.\n"))
        with self.assertRaises(TimeoutError) as failed:
            host.execute("different", Path("input"), {}, time.perf_counter_ns() + 10**9)
        self.assertEqual(str(failed.exception), "child exceeded remaining wall budget")

    def test_order_independent_pipeline_and_no_private_stderr(self):
        lines = b"@walk-41.000010@ du -s .\r\n@walk-42.020000@ wc -l\n@walk-42.010000@ find .\nprivate data\n"
        view = probe.breakdown(lines, b"1\t.\n203\n", True, 42_210_001)
        self.assertEqual(view["du_until_pipeline_us"], 1_009_990)
        self.assertEqual(view["pipeline_to_exit_us"], 200_001)
        self.assertTrue(view["du_completed"])
        self.assertEqual(view["stderr_other_lines"], 1)
        self.assertNotIn("private data", str(view))

    def test_missing_and_duplicate_traces(self):
        mark = b"@walk-11.120000@ du -s .\n"
        self.assertEqual(probe.breakdown(b"", b"", False, 0)["last_observation"], "before trace")
        self.assertEqual(probe.breakdown(mark, b"32\t.\n", False, 0)["last_observation"], "du returned size")
        with self.assertRaises(ValueError):
            probe.parse_trace(mark + mark)

    def test_timeout_preserves_last_event_and_never_replays(self):
        host = Mock(bin=Path("bash"))
        host.capture.side_effect = subprocess.TimeoutExpired("bash", 15, stderr=b"@walk-11.120000@ du -s .\n")
        value = probe.trace_once(host, Path("input"), {}, probe.T3)
        self.assertEqual(value["status"], "TIMEOUT")
        self.assertFalse(value["trace"]["du_completed"])
        self.assertEqual(value["trace"]["last_observation"], "du")
        host.capture.assert_called_once()
        cmd = host.capture.call_args.args[0]
        self.assertEqual(cmd[-1], "du -s . && find . | wc -l")
        host.run.side_effect = TimeoutError
        self.assertEqual(probe.native_once(host, Path("input"), {}, probe.T3)["status"], "TIMEOUT")
        host.run.assert_called_once()

    def test_unexpected_count_is_ineligible(self):
        host = Mock()
        host.run.return_value = subprocess.CompletedProcess("probe", 0, b'{"files":100,"paths":1}', b"")
        data = probe.native_once(host, Path("input"), {}, replace(probe.T3, file_count=100))
        self.assertEqual(data["status"], "FAIL")
        self.assertNotIn("walk", data)
        self.assertEqual(len(build_cases()), 9)
        self.assertNotIn(50_000, {row.file_count for row in build_cases()})


def entry(name, step=0, attributes=0):
    data = name.encode("utf-16-le")
    raw = ntfs.HEADER.pack(step, 42, 48, attributes, len(data)) + data
    return raw.ljust(step, b"\x00")


class NativeWalk(unittest.TestCase):
    def test_single_process_mode_refuses_shell_or_other_script(self):
        end = time.perf_counter_ns() + 10**9
        for argv in (["bash", "-c", "true"], [sys.executable, "-IB", "other.py", "--fixture"]):
            with self.assertRaises(ValueError):
                probe.PythonWorkers.run(argv, Path("input"), {}, end)

    @unittest.skipUnless(sys.platform == "win32", "native Windows diagnostic")
    def test_standalone_preflight_needs_no_kit_or_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            try:
                probe.require_arm("ntfs", root)
            except Blocked:
                self.skipTest("requires local NTFS")
            out = root / "native check"
            p = subprocess.run(
                [sys.executable, "-IB", probe.__file__, "--probe", "native-check", "--out", str(out)],
                cwd=root,
                capture_output=True,
                check=False,
                timeout=28,
            )
            self.assertEqual(p.returncode, 0, p.stderr[-512:])
            report = json.loads((out / "result.json").read_text(encoding="utf8"))
            self.assertEqual(report["cleanup"], "COMPLETE")
            self.assertEqual(report["status"], "PASS")
            self.assertEqual(report["timing"], "INELIGIBLE")
            self.assertEqual(report["walk"]["paths"], 203)
            self.assertEqual(report["walk"]["logical_bytes"], 371667)
            self.assertFalse((out / "T3-check/input").exists())
            self.assertNotIn("build", report["host"])

    def test_multiple_entries_and_non_ascii_name(self):
        block = entry(".", 72, ntfs.DIRECTORY) + entry("..", 72, ntfs.DIRECTORY) + entry("名字")
        self.assertEqual(list(ntfs.entries(block)), [("名字", False, 42, 48)])

    def test_reject_invalid_entries_without_following_them(self):
        for malformed in (
            entry("jump", 8),
            entry("jump", 81),
            entry("d0", attributes=ntfs.REPARSE),
            entry("d0")[:-1],
            entry(""),
            b"",
            entry("d0", 72),
        ):
            with self.subTest(raw=malformed), self.assertRaises(ValueError):
                list(ntfs.entries(malformed))

    def test_exact_generator_geometry(self):
        top = [("d0", True, 0, 0)]
        files = [(f"f{i}", False, (i * 37) % 4097, 4096) for i in range(100)]
        reader = Mock(queries=4, directory_bytes=4096, allocated_kib=4)
        reader.read.side_effect = [top, files]
        result = ntfs.walk(Path("root"), 100, reader)
        self.assertEqual(result["paths"], 102)
        self.assertEqual(result["files"], 100)
        self.assertEqual(result["per_entry_rounded_kib"], 404)
        for wrong in (files[1:], files + files[:1], files[1:] + [("f0", False, 1, 4096)]):
            reader.read.side_effect = [top, wrong]
            with self.assertRaises(ValueError):
                ntfs.walk(Path("root"), 100, reader)
        for invalid in ([], [("..", True, 0, 0)], [("d0", False, 0, 0)]):
            reader.read.side_effect = [invalid]
            with self.assertRaises(ValueError):
                ntfs.walk(Path("root"), 100, reader)

    @unittest.skipUnless(sys.platform == "win32", "NTFS directory information")
    def test_independent_small_tree_against_git_bash(self):
        shell = Path(os.environ["ProgramFiles"]) / "Git/usr/bin/bash.exe"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve() / "fresh"
            try:
                probe.require_arm("ntfs", folder.parent)
            except Blocked:
                self.skipTest("requires local NTFS")
            generate_tiny_files_tree(folder, 200)
            data = ntfs.walk(folder, 200, ntfs.DirectoryReader())
            self.assertEqual(data["paths"], 203)
            self.assertEqual(data["logical_bytes"], 371667)
            if not shell.is_file():
                self.skipTest("requires Git for Windows")
            env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "WINDIR", "COMSPEC")}
            env.update(PATH=str(shell.parent), HOME=str(folder.parent), LC_ALL="C", CHERE_INVOKING="1")
            batch = subprocess.run(
                [str(shell), "--noprofile", "--norc", "-o", "pipefail", "-c", probe.COMMAND],
                cwd=folder,
                capture_output=True,
                check=True,
                timeout=7,
                env=env,
            )
            size, paths = batch.stdout.splitlines()
            self.assertEqual(int(paths), data["paths"])
            self.assertEqual(int(size.split()[0]), data["per_entry_rounded_kib"])
