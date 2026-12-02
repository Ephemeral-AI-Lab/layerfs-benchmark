"""Unit tests for `fs-workspace-one-shot/tiny-files-read`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class TinyFilesReadCasesTests(unittest.TestCase):
    def test_row_count_and_budgets(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 9)
        self.assertEqual([r.case for r in rows], ["T1", "T1", "T1", "T2", "T2", "T2", "T3", "T3", "T3"])
        for r in rows:
            if r.size_label == "100k":
                self.assertEqual(r.budget_s, 25.0)
                self.assertEqual(r.prep_budget_s, 300.0)
            else:
                self.assertEqual(r.budget_s, 15.0)


if __name__ == "__main__":
    unittest.main()
