"""The README indexes built from published reports."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import readme_index


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class Index(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        write(self.root / "README.md", "# repo\n\n<!-- index:begin -->\n<!-- index:end -->\n")
        write(self.root / "fs-basic/README.md", "# fs-basic\n> run order: 2\n\nStandard tools.\n\nSpec: [p#24](https://x/24).\n")
        write(self.root / "fs-storage/README.md", "# fs-storage\n> run order: 1\n\nStore bytes.\n")
        write(self.root / "fs-basic/aa/README.md", "# aa — reads files\n> group: workspace · measures: speed, storage\n\n## Past runs\n\n<!-- runs:begin -->\n<!-- runs:end -->\n")
        write(self.root / "fs-storage/bb/README.md", "# bb — moves Stores\n> group: storage · measures: storage\n\n<!-- runs:begin -->\n<!-- runs:end -->\n")
        sha_old, sha_new = "1" * 40, "2" * 40
        write(self.root / f"result/2026-01-01/aa/{sha_old}/report.md", "# aa\n\n**Diagnostic terminal: PASS.** rest\n")
        write(self.root / f"result/2026-02-01/aa/{sha_old}/report.md", "# aa\n\n**Superseded by the [newer](../x/report.md).** old\n")
        write(self.root / f"result/2026-02-01/aa/{sha_new}/report.md", "# aa\n\n**Outcome: PASS\non both.** rest\n")

    def test_tables_are_written_and_then_current(self):
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 0)
        index = (self.root / "README.md").read_text()
        self.assertIn("| 2 | [fs-basic](#fs-basic) | Standard tools. | [p#24](https://x/24) | [aa](fs-basic/aa/) |", index)
        self.assertIn("| 1 | [fs-storage](#fs-storage) | Store bytes. | — | [bb](fs-storage/bb/) |", index)
        self.assertIn("## fs-basic", index)
        # run order, not name order: fs-storage (1) comes before fs-basic (2)
        self.assertLess(index.index("| 1 | [fs-storage]"), index.index("| 2 | [fs-basic]"))
        self.assertLess(index.index("## fs-storage"), index.index("## fs-basic"))
        self.assertIn("| [aa](fs-basic/aa/) | workspace | speed, storage | reads files | 2026-02-01 · `22222222` · Outcome: PASS on both ·", index)
        self.assertIn("| [bb](fs-storage/bb/) | storage | storage | moves Stores | none yet |", index)
        runs = (self.root / "fs-basic/aa/README.md").read_text()
        rows = [line for line in runs.splitlines() if line.startswith("| 2026")]
        self.assertEqual([r.split(" | ")[0] for r in rows], ["| 2026-02-01", "| 2026-02-01", "| 2026-01-01"])
        self.assertIn("Superseded by the newer", rows[1])
        self.assertIn("No published runs yet.", (self.root / "fs-storage/bb/README.md").read_text())
        self.assertEqual(readme_index.main(["--root", str(self.root), "--check"]), 0)

    def test_a_campaign_report_is_listed_with_its_campaign(self):
        write(self.root / f"result/2026-03-01/aa/{'4' * 40}/final/report.md", "# aa\n\n**Outcome: PASS on four machines.** rest\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 0)
        index = (self.root / "README.md").read_text()
        self.assertIn("2026-03-01 · `44444444` (final) · Outcome: PASS on four machines ·", index)
        self.assertIn(f"result/2026-03-01/aa/{'4' * 40}/final/report.md", index)
        runs = (self.root / "fs-basic/aa/README.md").read_text()
        self.assertIn("| 2026-03-01 | `4444444444` (final) | Outcome: PASS on four machines |", runs)
        self.assertIn(f"[report](../../result/2026-03-01/aa/{'4' * 40}/final/report.md)", runs)

    def test_utf8_windows_preview_has_portable_links(self):
        relative = f"result/2026-05-01/aa/{'6' * 40}/windows-nfs/report.md"
        path = self.root / relative
        path.parent.mkdir(parents=True)
        path.write_text("# aa\n\n**没有跑。**\n", encoding="utf-8")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 0)
        for page, prefix in (("README.md", ""), ("fs-basic/aa/README.md", "../../")):
            content = (self.root / page).read_bytes()
            self.assertNotIn(b"\r\n", content)
            self.assertIn("没有跑。", content.decode("utf-8"))
            self.assertIn(f"[report]({prefix}{relative})", content.decode("utf-8"))

    def test_runs_of_one_date_are_ordered_by_the_commit_that_added_them(self):
        def git(*args, when=None):
            env = {"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when} if when else {}
            subprocess.run(
                ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                check=True, capture_output=True, timeout=60, env={**os.environ, **env},
            )

        early, late, fresh = "5" * 40, "6" * 40, "7" * 40
        # paths sort early < late, so the add order must also put `late` before `early`
        write(self.root / f"result/2026-04-01/aa/{late}/b/report.md", "# aa\n\n**Late.** rest\n")
        write(self.root / f"result/2026-04-01/aa/{early}/report.md", "# aa\n\n**Early.** rest\n")
        git("init", "-q")
        git("add", f"result/2026-04-01/aa/{early}")
        git("commit", "-q", "-m", "early", when="2026-04-01T10:00:00Z")
        git("add", "-A")
        git("commit", "-q", "-m", "late", when="2026-04-01T12:00:00Z")
        write(self.root / f"result/2026-04-01/aa/{fresh}/report.md", "# aa\n\n**Fresh.** rest\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 0)
        rows = [line for line in (self.root / "fs-basic/aa/README.md").read_text().splitlines() if line.startswith("| 2026-04-01")]
        self.assertEqual([r.split(" | ")[2] for r in rows], ["Fresh", "Late", "Early"])
        self.assertIn("2026-04-01 · `77777777` · Fresh ·", (self.root / "README.md").read_text())

    def test_a_runner_verdict_keeps_its_counts_and_cleanup(self):
        write(self.root / f"result/2026-05-01/aa/{'8' * 40}/report.md",
              "# aa\n\n**Diagnostic terminal: INCOMPLETE.** 9 rows; execution {'PASS': 9}. Final cleanup: **INCOMPLETE**.\n\nMore.\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 0)
        runs = (self.root / "fs-basic/aa/README.md").read_text()
        self.assertIn("| Diagnostic terminal: INCOMPLETE. 9 rows; execution {'PASS': 9}. Final cleanup: INCOMPLETE |", runs)
        self.assertNotIn("More", runs)

    def test_check_reports_a_stale_block(self):
        self.assertEqual(readme_index.main(["--root", str(self.root), "--check"]), 1)

    def test_an_unknown_measure_is_refused(self):
        write(self.root / "fs-storage/bb/README.md", "# bb — moves\n> group: storage · measures: correctness\n<!-- runs:begin -->\n<!-- runs:end -->\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 2)

    def test_an_unknown_group_is_refused(self):
        write(self.root / "fs-storage/cc/README.md", "# cc — moves\n> group: transfer · measures: speed\n<!-- runs:begin -->\n<!-- runs:end -->\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 2)

    def test_a_batch_without_a_title_is_refused(self):
        write(self.root / "fs-other/README.md", "no title\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 2)

    def test_a_batch_title_must_name_its_folder(self):
        write(self.root / "fs-other/README.md", "# fs-misnamed\n> run order: 3\n\nWrong folder.\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 2)

    def test_a_batch_without_a_run_order_is_refused(self):
        write(self.root / "fs-other/README.md", "# fs-other\n\nNo run order.\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 2)

    def test_a_report_without_a_readme_header_is_refused(self):
        write(self.root / f"result/2026-01-01/cc/{'3' * 40}/report.md", "**PASS.**\n")
        self.assertEqual(readme_index.main(["--root", str(self.root)]), 2)


if __name__ == "__main__":
    unittest.main()
