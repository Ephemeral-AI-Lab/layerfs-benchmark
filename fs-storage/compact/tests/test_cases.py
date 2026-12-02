"""Unit tests for `fs-storage/compact`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class CompactCasesTests(unittest.TestCase):
    def test_r1_and_r2(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["R1", "R2"])
        self.assertEqual([(r.total_branches, r.remove_branches) for r in rows], [(20, 15), (100, 90)])


if __name__ == "__main__":
    unittest.main()
