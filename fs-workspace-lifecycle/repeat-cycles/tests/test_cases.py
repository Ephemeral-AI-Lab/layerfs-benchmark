"""Unit tests for `fs-workspace-lifecycle/repeat-cycles`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class RepeatCyclesCasesTests(unittest.TestCase):
    def test_w1_and_w2(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["W1", "W2"])
        self.assertEqual([r.cycles for r in rows], [20, 20])
        self.assertEqual([r.budget_s for r in rows], [25.0, 15.0])


if __name__ == "__main__":
    unittest.main()
