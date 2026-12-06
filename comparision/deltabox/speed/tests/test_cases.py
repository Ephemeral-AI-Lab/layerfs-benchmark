"""Static checks of the speed case table (no tool runs)."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import run  # noqa: E402


def test_five_cases_in_order():
    assert [c.name for c in run.CASES] == ["P1", "P2", "P3", "P4", "P5"]


def test_repeat_cases_call_counts():
    inputs_root = Path("/work/inputs")
    assert len(run.P1({}, inputs_root).commands()) == 20
    p2 = run.P2({}, inputs_root).commands()
    assert len(p2) == 16 and len(set(p2)) == 16


def test_every_case_runs_shell_and_both_tools():
    for case in run.CASES:
        assert "shell" in case.arms
        assert any(a.startswith("deltabox") for a in case.arms)
        assert any(a.startswith("layerfs") for a in case.arms)
