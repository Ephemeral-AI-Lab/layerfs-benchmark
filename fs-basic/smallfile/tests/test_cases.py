"""Unit tests for `fs-basic/smallfile`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases, parse_smallfile_figures


class SmallfileCasesTests(unittest.TestCase):
    def test_five_rows_and_parser(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["L01", "L02", "L03", "L04", "L05"])
        figs = parse_smallfile_figures("total files = 512\n1423.5 files per sec\n", "")
        self.assertEqual(figs, [("smallfile files/s", "1423.5 files/s")])


if __name__ == "__main__":
    unittest.main()
