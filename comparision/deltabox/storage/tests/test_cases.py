"""Static checks of the storage case table (no tool runs)."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cases import build_cases  # noqa: E402


def test_five_cases_in_order():
    assert [c.case for c in build_cases()] == ["T1", "T2", "T3", "T4", "T5"]


def test_t3_twenty_in_place_steps():
    t3 = {c.case: c for c in build_cases()}["T3"]
    assert len(t3.steps) == 20
    assert t3.steps[0] == "cp {in}/t3/v01/* ." and t3.steps[-1] == "cp {in}/t3/v20/* ."


def test_t4_writes_are_distinct_blocks_inside_the_file():
    t4 = {c.case: c for c in build_cases()}["T4"]
    seeks = [int(s.split("seek=")[1].split()[0]) for s in t4.steps]
    assert len(seeks) == 16 == len(set(seeks))
    assert all(0 <= s < 8192 for s in seeks)  # 32 MiB / 4 KiB blocks
    assert all("conv=notrunc" in s for s in t4.steps)


def test_t2_two_projects_from_empty():
    t2 = {c.case: c for c in build_cases()}["T2"]
    assert t2.projects == 2 and t2.start is None
