"""Unit tests for `fs-store-calls/file-writes`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class FileWritesCasesTests(unittest.TestCase):
    def test_10_rows(self) -> None:
        rows = build_cases()
        self.assertEqual([r.case for r in rows], [f"FW{i}" for i in range(1, 11)])


if __name__ == "__main__":
    unittest.main()
