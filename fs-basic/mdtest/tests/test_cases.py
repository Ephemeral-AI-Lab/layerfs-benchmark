"""Unit tests for `fs-basic/mdtest`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases, parse_mdtest_figures


class MdtestCasesTests(unittest.TestCase):
    def test_two_rows_and_parser(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["M01", "M02"])
        sample = (
            "   File creation               2100.123      2100.123      2100.123          0.000\n"
            "   File stat                   9500.500      9500.500      9500.500          0.000\n"
            "   File removal                3200.000      3200.000      3200.000          0.000\n"
        )
        figs = parse_mdtest_figures(sample, "")
        self.assertEqual(len(figs), 3)
        self.assertEqual(figs[0], ("File creation ops/s", "2100.1 ops/s"))


if __name__ == "__main__":
    unittest.main()
