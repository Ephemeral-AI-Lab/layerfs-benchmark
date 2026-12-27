"""Report-level negative tests never execute or simulate a measured command."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import native_host as host
import report_windows as report
import run_windows as runner


class Reports(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve() / "unavailable"
        with patch.object(runner, "require_arm", side_effect=host.Blocked("unavailable")):
            self.assertEqual(runner.launch(runner.NFS, self.folder, None), 77)
        self.data = report.verify(self.folder, runner.NFS)

    def replace(self, **fields):
        self.data["rows"][0].update(fields)
        for path, obj in (
            (self.folder / "results.json", self.data),
            (self.folder / "T1-1k.json", self.data["rows"][0]),
        ):
            path.write_text(json.dumps(obj), encoding="utf-8")

    def test_unrun_stays_visible(self):
        self.assertEqual(report.counts(self.data), "9 NOT_RUN")
        self.assertEqual(self.data["cleanup"], "NOT_RUN")
        self.assertIn("No Windows drive was mounted.", "\n".join(report.disposition([self.data])))
        self.assertEqual(report.growth([None, 50, 1000]), "—")
        self.assertEqual(report.growth([2, 3, 7]), "no")
        self.assertEqual(report.growth([10, 12, 20]), "no")
        self.assertEqual(report.growth([10, 12, 21]), "yes")

    def test_source_comparison_preserves_native_receipts_and_refuses_aliases(self):
        windows = {"source": {"src\\cases.py": "pin"}}
        linux = {"source": {"src/cases.py": "pin"}}
        self.assertEqual(report.source_index(windows), report.source_index(linux))
        self.assertIn("src\\cases.py", windows["source"])
        windows["source"].update(linux["source"])
        with self.assertRaisesRegex(ValueError, "ambiguous source"):
            report.source_index(windows)

    def test_old_preflight_cannot_supply_a_drive_result(self):
        source = report.source_index(self.data)
        data = dict(self.data, source=source)
        source[report.DRIVE_MODULE] = report.FIRST_PREFLIGHT
        report.check_sources(data)
        data["rows"][0]["status"] = "PASS"
        with self.assertRaisesRegex(ValueError, "unverified drive revision"):
            report.check_sources(data)
        source[report.DRIVE_MODULE] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source drift"):
            report.check_sources(data)

    def test_missing_receipt_is_an_error(self):
        (self.folder / "T2-10k.json").unlink()
        with self.assertRaises(FileNotFoundError):
            report.verify(self.folder, runner.NFS)

    def test_edited_command_is_an_error(self):
        self.replace(command="echo placeholder")
        with self.assertRaisesRegex(ValueError, "workload drift"):
            report.verify(self.folder, runner.NFS)

    def test_commit_evidence_is_an_error(self):
        self.replace(calls=[{"op": "workspace.commit"}])
        with self.assertRaisesRegex(ValueError, "unexpected Commit"):
            report.verify(self.folder, runner.NFS)

    def test_failed_row_cannot_claim_times(self):
        self.replace(status="TIMEOUT", phase_ms={"Mount": 1, "Exec": 1, "Commit": None, "Unmount": None})
        with self.assertRaisesRegex(ValueError, "invalid failure"):
            report.verify(self.folder, runner.NFS)

    def test_mislabeled_arm_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "wrong arm"):
            report.verify(self.folder, "ntfs")


if __name__ == "__main__":
    unittest.main()
