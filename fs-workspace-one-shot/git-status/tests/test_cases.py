"""Unit tests for `fs-workspace-one-shot/git-status`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import build_cases


class GitStatusCasesTests(unittest.TestCase):
    def test_three_sizes(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 3)
        self.assertEqual([r.size_label for r in rows], ["1k", "10k", "100k"])
        self.assertEqual(rows[2].budget_s, 25.0)


if __name__ == "__main__":
    unittest.main()
