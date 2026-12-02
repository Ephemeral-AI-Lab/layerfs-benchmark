"""Unit tests for `fs-workspace-one-shot/directory-ops`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class DirectoryOpsCasesTests(unittest.TestCase):
    def test_three_cases(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["N1", "N2", "N3"])
        self.assertEqual(rows[0].command, "mv tree tree2")
        self.assertEqual(rows[1].command, "rm -rf tree")
        self.assertIn("p1/p2/", rows[2].command)
        self.assertIn("/p50", rows[2].command)


if __name__ == "__main__":
    unittest.main()
