"""Unit tests for `fs-store-calls/branch-calls`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class BranchCallsCasesTests(unittest.TestCase):
    def test_15_rows(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 15)
        self.assertEqual({r.case for r in rows}, {"B1", "B3", "B5", "B6", "B7"})


if __name__ == "__main__":
    unittest.main()
