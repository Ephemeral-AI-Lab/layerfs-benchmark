"""Unit tests for `fs-workspace-lifecycle/branch-count`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class BranchCountCasesTests(unittest.TestCase):
    def test_six_rows(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 6)
        self.assertEqual([r.branch_count for r in rows], [1, 100, 1000, 1, 100, 1000])


if __name__ == "__main__":
    unittest.main()
