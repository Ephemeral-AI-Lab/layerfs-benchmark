"""Unit tests for `fs-store-calls/inherited-export`."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from cases import EXPECTED_SHA256, FIXTURE_BYTES, build_cases, fixture_payload


class InheritedExportCasesTests(unittest.TestCase):
    def test_8_rows(self) -> None:
        rows = build_cases()
        self.assertEqual(len(rows), 8)
        self.assertEqual({r.depth for r in rows}, {1, 10, 100, 1_000})
        self.assertEqual({r.arm for r in rows}, {"origin", "child"})

    def test_fixture_matches_issue_407(self) -> None:
        payload = fixture_payload(1)
        self.assertEqual(len(payload), FIXTURE_BYTES)
        self.assertEqual(
            EXPECTED_SHA256,
            "f6ac9b8979d300838ce6cba3ea4930fcef08856b6550b5facd25b72f10f50056",
        )


if __name__ == "__main__":
    unittest.main()
