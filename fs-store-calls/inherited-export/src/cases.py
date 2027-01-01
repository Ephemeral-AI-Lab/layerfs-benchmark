"""Case definitions for `fs-store-calls/inherited-export` (layerfs-project#407)."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib

FIXTURE_BYTES = 345
DEPTHS: tuple[int, ...] = (1, 10, 100, 1_000)
ARMS: tuple[str, ...] = ("origin", "child")
PAIRS_PER_DEPTH = 10


def fixture_payload(index: int) -> bytes:
    """Deterministic 345-byte `/timeline` payload matching layerfs-project#407."""
    return f"timeline-{index:08d}".encode("ascii").ljust(FIXTURE_BYTES, b".")


EXPECTED_SHA256 = hashlib.sha256(fixture_payload(1)).hexdigest()


@dataclass(frozen=True)
class InheritedExportCase:
    case: str
    arm: str
    depth: int
    expected: str


def build_cases() -> list[InheritedExportCase]:
    rows: list[InheritedExportCase] = []
    for depth in DEPTHS:
        for arm in ARMS:
            expected = (
                "flat (same-branch shortcut)"
                if arm == "origin"
                else "flat ideal; O(depth) if first-parent walk"
            )
            rows.append(
                InheritedExportCase(
                    case=f"export.{arm}",
                    arm=arm,
                    depth=depth,
                    expected=expected,
                )
            )
    return rows
