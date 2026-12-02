"""Unit tests for `fs-store-calls/file-reads`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class FileReadsCasesTests(unittest.TestCase):
    def test_10_rows(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(1 for r in rows if r.case == "FR5"), 3)
        self.assertEqual(sum(1 for r in rows if r.case == "FR6"), 3)


if __name__ == "__main__":
    unittest.main()
