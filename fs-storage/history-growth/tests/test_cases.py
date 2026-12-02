"""Unit tests for `fs-storage/history-growth`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class HistoryGrowthCasesTests(unittest.TestCase):
    def test_three_cases(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["H01", "H02", "H03"])
        self.assertTrue(rows[2].same_commit)


if __name__ == "__main__":
    unittest.main()
