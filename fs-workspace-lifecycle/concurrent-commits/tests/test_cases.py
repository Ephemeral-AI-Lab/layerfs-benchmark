"""Unit tests for `fs-workspace-lifecycle/concurrent-commits`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class ConcurrentCommitsCasesTests(unittest.TestCase):
    def test_three_k_values(self) -> None:
        rows = build_cases()
        self.assertEqual([r.k for r in rows], [2, 4, 8])


if __name__ == "__main__":
    unittest.main()
