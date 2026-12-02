"""Unit tests for `fs-storage/deltas`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class DeltasCasesTests(unittest.TestCase):
    def test_five_cases(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["M03", "M04", "M05", "M06", "M08"])
        self.assertEqual([r.commits for r in rows], [21, 21, 21, 6, 12])


if __name__ == "__main__":
    unittest.main()
