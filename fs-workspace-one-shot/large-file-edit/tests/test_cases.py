"""Unit tests for `fs-workspace-one-shot/large-file-edit`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class LargeFileEditCasesTests(unittest.TestCase):
    def test_row_count_and_matrix(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 10)
        self.assertEqual([r.case for r in rows], ["E1", "E1", "E2", "E2", "E3", "E3", "E4", "E4", "E5", "E5"])
        self.assertEqual({r.size_label for r in rows}, {"1 MiB", "100 MiB"})
        for r in rows:
            self.assertIn(f"SIZE={r.size_bytes}", r.command)
            self.assertEqual(r.budget_s, 15.0)


if __name__ == "__main__":
    unittest.main()
