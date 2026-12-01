"""Names the owner removed for good stay out of every live file."""

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# The Commit producer-count variable selected nothing in LayerFS and was
# removed for good (owner, 2026-12-02). Spelled in parts so this file does not
# name it.
RETIRED_NAMES = ("LAYERFS_CONSTRUCTION" + "_WORKERS",)
# Records of past runs keep what they recorded: published results, the archive,
# the frozen fs-bench-pro and the dated comparison run folders.
FROZEN = re.compile(r"^(?:result/|\.archive/|fs-bench-pro/|comparision/[^/]+/[^/]*\d{4}-\d{2}-\d{2}[^/]*/)")


def retired_name_hits(path, source):
    if FROZEN.match(path):
        return []
    return [number for number, line in enumerate(source.splitlines(), 1) if any(name in line for name in RETIRED_NAMES)]


class RetiredNameTests(unittest.TestCase):
    def test_frozen_records_are_the_only_exception(self):
        source = "ok\n" + RETIRED_NAMES[0] + "=1\n"
        for path in ("shared/src/runner.py", "AGENTS.md", "comparision/ovnfs/harness/compare.py"):
            self.assertEqual(retired_name_hits(path, source), [2])
        for path in (
            "result/2026-11-06/fio/x/report.md",
            ".archive/a.py",
            "fs-bench-pro/src/run.py",
            "comparision/ovnfs/rerun-2026-11-08-cold/harness/run.sh",
        ):
            self.assertEqual(retired_name_hits(path, source), [])

    def test_no_live_tracked_file_names_a_retired_name(self):
        listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], check=True, capture_output=True).stdout
        found = []
        for path in filter(None, listed.decode().split("\0")):
            try:
                source = (ROOT / path).read_text()
            except (FileNotFoundError, IsADirectoryError, UnicodeDecodeError):
                continue
            found += [f"{path}:{line}" for line in retired_name_hits(path, source)]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
