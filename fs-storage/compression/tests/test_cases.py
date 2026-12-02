"""Unit tests for `fs-storage/compression`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class CompressionCasesTests(unittest.TestCase):
    def test_three_cases(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["M01", "M07", "M10"])
        self.assertEqual([r.commits for r in rows], [1, 3, 7])


if __name__ == "__main__":
    unittest.main()
