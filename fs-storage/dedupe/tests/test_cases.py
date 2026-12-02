"""Unit tests for `fs-storage/dedupe`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class DedupeCasesTests(unittest.TestCase):
    def test_three_rows(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 3)
        self.assertEqual([r.route for r in rows], ["workspace", "init", "init"])


if __name__ == "__main__":
    unittest.main()
