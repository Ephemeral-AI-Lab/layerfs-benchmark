"""Case definitions for `comparision/deltabox/storage`.

A case is a starting tree (the accepted state every arm begins from) and a
list of steps. Each step is one shell command run in the project folder,
followed by one accept: a LayerFS Commit, a deltabox-lite commit, or a Git
commit. `{in}` in a command is the inputs folder.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class StorageCase:
    case: str
    description: str
    start: str | None  # input name copied in as the starting tree; None = empty
    steps: tuple[str, ...]
    projects: int = 1  # T2 runs the same steps in this many projects of one Store
    isolates: str = ""
    origin: str = ""
    notes: tuple[str, ...] = field(default_factory=tuple)


def _t4_steps() -> tuple[str, ...]:
    # 16 in-place 4 KiB writes at 4 KiB block k*512+37 of the 8,192 blocks.
    return tuple(
        f"dd if={{in}}/t4-patch.bin of=big.bin bs=4096 skip={k} seek={k * 512 + 37} count=1 conv=notrunc status=none"
        for k in range(16)
    )


def build_cases() -> list[StorageCase]:
    return [
        StorageCase(
            "T1",
            "50 MB tree (50 random 1,000,000 B files), then `cp -r` x10 in one change",
            "t1_base",
            ("for i in 1 2 3 4 5 6 7 8 9 10; do cp -r base copy_$i; done",),
            isolates="deduplication within one change",
            origin="fs-storage/dedupe M02",
        ),
        StorageCase(
            "T2",
            "S1 node_modules installed (cp -a) into 2 empty projects of one Store",
            None,
            ("cp -a /opt/data/s1/node_modules ./node_modules",),
            projects=2,
            isolates="deduplication across projects; undo cost of new files",
            origin="fs-storage/dedupe M09, cut from 10 projects to 2, Workspace route",
        ),
        StorageCase(
            "T3",
            "100 text files (16-64 KiB, ~4.2 MB), 20 changes of 1% of lines, overwrite in place",
            "t3_v00",
            tuple(f"cp {{in}}/t3/v{n:02d}/* ." for n in range(1, 21)),
            isolates="delta encoding on text",
            origin="fs-storage/deltas M03",
        ),
        StorageCase(
            "T4",
            "one 32 MiB random file, 16 in-place 4 KiB writes, accept each",
            "t4_base",
            _t4_steps(),
            isolates="small edits to a large incompressible file",
            origin="deltabox-lite README microbenchmark (32 MiB file size)",
        ),
        StorageCase(
            "T5",
            "~32 MiB each of Python source (click), JSON (S1) and random bytes, one change",
            None,
            ("cp {in}/t5/* .",),
            isolates="compression, plus chunk dedupe of each text file's repeated sample (each repeats an at most 8 MiB sample to 32 MiB)",
            origin="fs-storage/compression M10 subset",
        ),
    ]
