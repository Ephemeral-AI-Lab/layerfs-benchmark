"""Unit tests for `fs-basic/fio`."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases, parse_fio_figures


class FioCasesTests(unittest.TestCase):
    def test_four_rows_and_json_parser(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], ["F01", "F02", "F03", "F04"])
        sample = json.dumps({"jobs": [{"read": {"io_bytes": 0}, "write": {"io_bytes": 67108864, "bw_bytes": 104857600, "iops": 100.0}}]})
        figs = parse_fio_figures(sample, "")
        self.assertEqual(figs, [("fio write MiB/s", "100.0 MiB/s"), ("fio write IOPS", "100.0 IOPS")])


if __name__ == "__main__":
    unittest.main()
