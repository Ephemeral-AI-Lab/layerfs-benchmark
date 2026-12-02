"""Unit tests for `fs-workspace-one-shot/tiny-files-write`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class TinyFilesWriteCasesTests(unittest.TestCase):
    def test_row_count_and_t5_sizes(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 8)
        t5 = [r for r in rows if r.case == "T5"]
        self.assertEqual([r.size_label for r in t5], ["1k", "10k"])
        self.assertTrue(all(r.starts_empty for r in t5))
        self.assertEqual(t5[1].budget_s, 25.0)


if __name__ == "__main__":
    unittest.main()
