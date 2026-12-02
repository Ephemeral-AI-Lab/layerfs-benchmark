"""Unit tests for `fs-workspace-lifecycle/history-depth`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class HistoryDepthCasesTests(unittest.TestCase):
    def test_six_rows_and_prep_budget(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 6)
        self.assertEqual([r.depth for r in rows], [10, 100, 1000, 10, 100, 1000])
        for r in rows:
            if r.depth == 1000:
                self.assertEqual(r.prep_budget_s, 300.0)


if __name__ == "__main__":
    unittest.main()
