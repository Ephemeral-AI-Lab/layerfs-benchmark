"""Small runner checks. No benchmark command uses a registered-size input."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import native_host as host
import native_nfs as nfs
import run_windows as runner
from cases import build_cases


class Rows(unittest.TestCase):
    def test_exact_plan(self):
        rows = runner.plan()
        self.assertEqual([r["id"] for r in rows], [f"T{i}-{s}k" for i in (1, 2, 3) for s in (1, 10, 100)])
        for row, case in zip(rows, build_cases(), strict=True):
            self.assertEqual(
                (row["files"], row["command"], row["budget_s"], row["prep_budget_s"]),
                (case.file_count, case.command, case.budget_s, case.prep_budget_s),
            )
            self.assertEqual(row["commit"], "NOT_RUN")
            self.assertIsNone(row["phase_ms"]["Commit"])
            self.assertEqual(row["cache"], "INELIGIBLE")

    def test_missing_client_never_calls_cli_or_seeds(self):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder).resolve() / "missing"
            with (
                patch.object(runner, "require_arm", side_effect=host.Blocked("client absent")),
                patch.object(runner, "Host") as stub,
            ):
                self.assertEqual(runner.launch("windows-nfs", dest, None), 77)
                stub.assert_not_called()
            results = json.loads((dest / "results.json").read_text())
            self.assertEqual(results["cleanup"], "NOT_RUN")
            self.assertEqual(len(results["rows"]), 9)
            for row in results["rows"]:
                self.assertEqual(row["status"], "NOT_RUN")
                self.assertEqual(row["reason"], "client absent")
                self.assertFalse(row["calls"])
                self.assertFalse((dest / row["id"]).exists())
            with self.assertRaises(FileExistsError):
                runner.launch("windows-nfs", dest, None)

    def test_walk_uses_native_output(self):
        case = build_cases()[6]
        self.assertEqual(runner.walk_result(b"128\t.\n1011\n", case), {"du_blocks": 128, "paths": 1011})
        for data in [b"64\t.\n1000\n", b"\n", b"bad\n1011\n"]:
            with self.assertRaises(host.Failure):
                runner.walk_result(data, case)

    def test_cleanup_never_erases_unfamiliar_input(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root).resolve() / "T1-1k" / "input"
            folder.mkdir(parents=True)
            (folder / "unrelated").write_text("keep")
            with self.assertRaises((host.Blocked, OSError)):
                runner.release_input(folder, 10)
            self.assertEqual((folder / "unrelated").read_text(), "keep")
            with self.assertRaises(host.Failure):
                runner.release_input(folder.parent, 1)

    def test_timeout_does_not_publish_phase_times(self):
        row = runner.fresh(build_cases()[2])
        row["phase_ms"]["Mount"] = 1
        runner.reject(row, "Exec", TimeoutError("deadline"))
        self.assertEqual(row["status"], "TIMEOUT")
        self.assertTrue(all(v is None for v in row["phase_ms"].values()))

    def test_expected_mapping_only(self):
        cap = "a" * 32
        nfs.validate_share("Z:", r"\\127.0.0.1" + "\\" + cap)
        nfs.validate_share("Y:", "127.0.0.2:/" + cap)
        nfs.validate_share("D:", "127.0.0.23:/" + cap)
        for letter in ("C:", "A:", "z:", "D"):
            with self.assertRaises(host.Failure):
                nfs.validate_share(letter, "127.0.0.23:/" + cap)
        for value in [
            r"\\127.0.0.2" + "\\" + cap,
            "127.0.0.1:/" + cap + "/sub",
            "127.0.0.1:/x",
            "127.0.0.12:/" + cap,
        ]:
            with self.assertRaises(host.Failure):
                nfs.validate_share("Z:", value)

    def test_rejects_an_already_allocated_letter_even_when_share_looks_valid(self):
        class Fake:
            kit = Path("kit")

        reply = {"ws": "desk:bench", "kind": "Mounted", "path": "Y:\\"}
        session = nfs.Session(Fake(), Path("."), {}, runner.fresh(build_cases()[0]))
        session.free = frozenset({"Z:", "X:"})
        with (
            patch.object(session, "call", return_value=reply),
            patch.object(nfs, "share") as share,
            self.assertRaises(host.Failure),
        ):
            session.mount(time.perf_counter_ns() + 1_000_000_000)
        share.assert_not_called()
        self.assertIsNone(session.mapping)

    def test_lower_free_drive_uses_the_correct_loopback_address(self):
        class Fake:
            kit = Path("kit")

        reply = {"ws": "desk:bench", "kind": "Mounted", "path": "X:\\"}
        session = nfs.Session(Fake(), Path("."), {}, runner.fresh(build_cases()[0]))
        session.free = frozenset({"X:"})
        with (
            patch.object(session, "call", return_value=reply),
            patch.object(nfs, "share", return_value="127.0.0.3:/" + "c" * 32),
            patch.object(nfs, "volume", return_value="device"),
        ):
            self.assertEqual(session.mount(time.perf_counter_ns() + 1_000_000_000), Path("X:\\"))
        self.assertEqual(session.row["drive"], "X:")

    def test_safety_release_never_replays_uncertain_mutation(self):
        class Fake:
            kit = Path("kit")

        for pending in ("workspace.mount", "workspace.unmount", "sandbox.close", "store.remove"):
            session = nfs.Session(Fake(), Path("."), {}, runner.fresh(build_cases()[1]))
            session.pending = pending
            session.owned = ["store", "sandbox"]
            with patch.object(session, "call") as call, self.assertRaises(host.Failure):
                session.release()
            call.assert_not_called()
            self.assertEqual(session.row["retained"], ["store", "sandbox"])

    def test_public_cli_readonly_grammar_and_cleanup(self):
        class Fake:
            kit = Path("kit")

        answers = [
            {"name": "tiny", "machine": "native", "profile": "disposable"},
            {},
            {},
            {"name": "desk", "route": "nfs", "read_only": True},
            {"route": "nfs", "read_only": True, "project": "tiny/read", "workspaces": [], "state": "running"},
            {"ws": "desk:bench", "kind": "Mounted", "path": "Z:\\"},
            {"kind": "Unmounted"},
            {"kind": "Closed", "unknown": []},
            {"removed": "tiny"},
        ]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            row = runner.fresh(build_cases()[0])
            session = nfs.Session(Fake(), root, {"LAYERFS_HOME": str(root / "home")}, row)
            remote = "127.0.0.1:/" + "0" * 32
            with (
                patch.object(nfs, "available", return_value=frozenset({"Z:"})),
                patch.object(nfs, "daemon_pids"),
                patch.object(nfs, "new_daemon") as daemon,
                patch.object(nfs, "share", return_value=remote),
                patch.object(nfs, "volume", side_effect=["device", "device", None]),
                patch.object(
                    nfs.subprocess,
                    "run",
                    side_effect=[
                        subprocess.CompletedProcess([], 0, json.dumps(obj).encode(), b"") for obj in answers
                    ],
                ) as service,
            ):
                daemon.return_value.exited.return_value = True
                end = time.perf_counter_ns() + 3_000_000_000
                session.prepare(root / "input", end)
                self.assertEqual(session.mount(end), Path("Z:\\"))
                session.finish(end)
                session.release()
                args = [x.args[0][1:] for x in service.call_args_list]
                self.assertEqual(len(args), 9)
                self.assertEqual(
                    args[3],
                    ["sandbox", "create", "tiny/read", "desk", "native", "--kernel", "nfs", "--read-only"],
                )
                self.assertEqual(args[5], ["workspace", "mount", "desk", "lane", "--name", "bench"])
                self.assertEqual(args[6], ["workspace", "unmount", "desk:bench"])
                self.assertFalse([v for v in args if "commit" in v or "--force" in v or "nfs-tcp" in v])
                self.assertEqual(row["retained"], [])
                self.assertIsNone(row["uncertain"])

    def test_host_shell_and_tree(self):
        if host.WINDOWS and not os.getenv("BENCH_TEST_KIT"):
            self.skipTest("Windows release kit not supplied")
        kit = Path(os.environ["BENCH_TEST_KIT"]) if host.WINDOWS else None
        h = host.Host("ntfs" if host.WINDOWS else "wsl2-ext4", kit)
        with tempfile.TemporaryDirectory() as base:
            root = Path(base).resolve()
            folder = root / "T2-1k" / "input"
            runner.generate_tiny_files_tree(folder, 201)
            env = h.environment(folder.parent)
            self.assertEqual((folder / "d0/f0").stat().st_size, 0)
            self.assertEqual((folder / "d2/f0").stat().st_size, (200 * 37) % 4097)
            for c in build_cases()[::3]:
                res = h.execute(c.command, folder, env, time.perf_counter_ns() + 6_000_000_000)
                self.assertEqual((res.returncode, res.stderr), (0, b""))
                if c.case == "T3":
                    self.assertEqual(res.stdout.splitlines()[1].strip(), b"205")
                else:
                    self.assertEqual(res.stdout, b"")
            failure = h.execute("false | cat", folder, env, time.perf_counter_ns() + 3_000_000_000)
            self.assertNotEqual(failure.returncode, 0)
            with self.assertRaises(TimeoutError):
                h.execute("sleep 25 | cat", folder, env, time.perf_counter_ns() + 150_000_000)
            runner.release_input(folder, 201)
            self.assertFalse(folder.exists())


if __name__ == "__main__":
    unittest.main()
