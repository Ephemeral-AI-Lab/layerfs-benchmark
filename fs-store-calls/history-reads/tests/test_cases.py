"""Unit tests for `fs-store-calls/history-reads`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class HistoryReadsCasesTests(unittest.TestCase):
    def test_18_rows(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 18)
        self.assertEqual({r.case for r in rows}, {"H3", "H4", "H5", "H6", "H7", "H8"})


if __name__ == "__main__":
    unittest.main()
